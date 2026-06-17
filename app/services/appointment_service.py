import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.appointment import Appointment
from app.models.vehicle import Vehicle
import uuid
from app.models.user import User

def assign_sales(db: Session, vehicle_id: str, appointment_time: datetime) -> dict:
    """自动分配销售人员（含工作时间+权重+冲突切换）"""
    import json
    from app.models.user import User, SalesProfile
    
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    brand = vehicle.brand if vehicle else ""
    
    # 获取所有活跃销售
    sales_users = db.query(User).filter(
        User.role == "sales",
        User.is_active == True
    ).all()
    
    candidates = []
    weekday = appointment_time.strftime("%A").lower()
    time_str = appointment_time.strftime("%H:%M")
    
    for user in sales_users:
        profile = db.query(SalesProfile).filter(SalesProfile.user_id == user.id).first()
        if not profile:
            continue
        
        # 检查工作时间
        schedule = json.loads(profile.work_schedule) if profile.work_schedule else {}
        today_schedule = schedule.get(weekday, {})
        if today_schedule:
            work_start = today_schedule.get("start", "09:00")
            work_end = today_schedule.get("end", "18:00")
            if not (work_start <= time_str <= work_end):
                continue  # 不在工作时间
        
        # 品牌匹配度
        specialties = [s.strip() for s in profile.specialty_brands.split(",") if s.strip()]
        priority = 1 if brand in specialties else 2
        
        # 当天已预约数
        target_date = appointment_time.date()
        day_start = datetime.combine(target_date, datetime.min.time())
        day_end = day_start + timedelta(days=1)
        count = db.query(Appointment).filter(
            Appointment.assigned_sales_id == user.id,
            Appointment.appointment_time >= day_start,
            Appointment.appointment_time < day_end,
            Appointment.status.in_(["pending", "confirmed"]),
        ).count()
        
        if count < profile.max_appointments_per_day:
            candidates.append({
                "id": user.id,
                "name": user.display_name,
                "phone": user.phone,
                "priority": priority,
                "weight": profile.weight,
                "today_count": count,
            })
    
    if not candidates:
        raise ValueError("当前时段无可用销售，请选择其他时间")
    
    # 排序：先按优先级，再按权重（高优先），再按今日预约数（少优先）
    candidates.sort(key=lambda x: (x["priority"], -x["weight"], x["today_count"]))
    selected = candidates[0]
    
    return {
        "id": selected["id"],
        "name": selected["name"],
        "phone": selected.get("phone", ""),
        "reason": f"品牌匹配({brand})" if selected["priority"] == 1 else "按权重分配",
    }


def create_appointment(
    db: Session,
    vehicle_id: str,
    customer_name: str,
    customer_phone: str,
    appointment_time: datetime,
    customer_remark: Optional[str] = None,
) -> Dict[str, Any]:
    """创建预约"""
    # 检查车辆是否存在且已上架
    vehicle = db.query(Vehicle).filter(
        Vehicle.id == vehicle_id,
        Vehicle.review_status == "approved"
    ).first()
    if not vehicle:
        raise ValueError("车辆不存在或未上架")
    
    # 检查时间段是否被占用
    existing = db.query(Appointment).filter(
        Appointment.vehicle_id == vehicle_id,
        Appointment.appointment_time == appointment_time,
        Appointment.status.in_(["pending", "confirmed"]),
    ).first()
    if existing:
        raise ValueError("该时间段已被预约")
    
    # 自动分配销售
    sales = assign_sales(db, vehicle_id, appointment_time)
    
    appointment = Appointment(
        id=str(uuid.uuid4()),
        vehicle_id=vehicle_id,
        customer_name=customer_name,
        customer_phone=customer_phone,
        customer_remark=customer_remark,
        appointment_time=appointment_time,
        assigned_sales_id=sales["id"],
        status="pending",
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    
    return {
        "id": appointment.id,
        "vehicle_id": appointment.vehicle_id,
        "customer_name": appointment.customer_name,
        "appointment_time": str(appointment.appointment_time),
        "assigned_sales": sales,
        "status": appointment.status,
    }


def _get_sales_info(db: Session, sales_id: str) -> dict:
    """根据销售ID获取用户信息"""
    if not sales_id:
        return {}
    user = db.query(User).filter(User.id == sales_id).first()
    if user:
        return {"id": user.id, "name": user.display_name, "phone": user.phone}
    return {}

def get_appointment(db: Session, appointment_id: str) -> Optional[Dict]:
    """查询预约详情"""
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        return None
    
    # sales_info = next((s for s in SALES_STAFF if s["id"] == appt.assigned_sales_id), {})
    sales_info = _get_sales_info(db, appt.assigned_sales_id)
    return {
        "id": appt.id,
        "vehicle_id": appt.vehicle_id,
        "customer_name": appt.customer_name,
        "customer_phone": appt.customer_phone,
        "customer_remark": appt.customer_remark,
        "appointment_time": str(appt.appointment_time),
        "assigned_sales": {"id": sales_info.get("id"), "name": sales_info.get("name")},
        "status": appt.status,
        "created_at": str(appt.created_at),
    }


def update_appointment_status(
    db: Session,
    appointment_id: str,
    status: str,
    current_user: dict = None,          # 当前登录用户信息 {"user_id": ..., "role": ...}
) -> Dict:
    """
    更新预约状态（确认/完成/取消）
    
    权限控制：
    - 只有分配给该预约的销售本人或管理员才能确认
    - 管理员和销售本人可以取消
    - 完成状态可由销售或管理员操作
    
    确认后会生成模板消息，并记录通知。
    """
    valid_statuses = ["confirmed", "completed", "cancelled"]
    if status not in valid_statuses:
        raise ValueError(f"无效状态: {status}，可选: {valid_statuses}")
    
    # 查询预约
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise ValueError("预约不存在")
    
    # ── 权限检查 ──
    if current_user is None:
        raise PermissionError("需要登录才能操作")
    
    user_id = current_user.get("user_id")
    role = current_user.get("role")
    
    # 管理员可以操作一切
    if role != "admin":
        # 销售只能操作分配给自己的预约
        if role == "sales" and appt.assigned_sales_id != user_id:
            raise PermissionError("您只能操作分配给您的预约")
        # 客户只能取消自己的预约（如果客户有权限取消的话，这里简单限制）
        if role == "customer" and status != "cancelled":
            raise PermissionError("客户只能取消预约")
        # 其他角色（如销售）也不能随意改别人的
        if role == "sales" and status not in ["confirmed", "completed", "cancelled"]:
            raise PermissionError("销售只能确认、完成或取消预约")
    
    # ── 状态更新 ──
    old_status = appt.status
    appt.status = status
    appt.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(appt)
    
    # ── 确认后的通知逻辑 ──
    message = None
    if status == "confirmed" and old_status != "confirmed":
        # 获取销售信息
        sales_user = db.query(User).filter(User.id == appt.assigned_sales_id).first()
        # 获取车辆信息
        vehicle = db.query(Vehicle).filter(Vehicle.id == appt.vehicle_id).first()
        
        if sales_user and vehicle:
            message = (
                f"【二手车行】销售服务人员：{sales_user.display_name} "
                f"确定了预约时间，电话号码为：{sales_user.phone}。"
                f"您预约的车辆：{vehicle.brand} {vehicle.model}，"
                f"预约时间：{appt.appointment_time.strftime('%Y-%m-%d %H:%M')}。"
                f"请按时来看车，如有变动请联系我们。"
            )
            # 打印通知（实际应发送短信/邮件）
            print(f"[通知] 发送给 {appt.customer_name}({appt.customer_phone}): {message}")
            
            # 保存通知记录（如果存在Notification模型）
            try:
                from app.models.notification import Notification
                notif = Notification(
                    id=str(uuid.uuid4()),
                    user_id=appt.assigned_sales_id,   # 触发者（销售）
                    appointment_id=appointment_id,
                    recipient_phone=appt.customer_phone,
                    message=message,
                    status="sent",
                )
                db.add(notif)
                db.commit()
            except ImportError:
                # 如果未创建Notification模型，忽略
                pass
    
    return {
        "id": appt.id,
        "status": appt.status,
        "previous_status": old_status,
        "message": message,
    }


def list_appointments(
    db: Session,
    sales_id: Optional[str] = None,
    status: Optional[str] = None,
    date: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
) -> Dict:
    """预约列表（支持筛选）"""
    query = db.query(Appointment)
    
    if sales_id:
        query = query.filter(Appointment.assigned_sales_id == sales_id)
    if status:
        query = query.filter(Appointment.status == status)
    if date:
        day = datetime.strptime(date, "%Y-%m-%d")
        query = query.filter(
            Appointment.appointment_time >= day,
            Appointment.appointment_time < day + timedelta(days=1),
        )
    
    total = query.count()
    appts = query.order_by(Appointment.appointment_time.asc()).offset(offset).limit(limit).all()
    
    results = []
    for a in appts:
        # sales_info = next((s for s in SALES_STAFF if s["id"] == a.assigned_sales_id), {})
        sales_info = _get_sales_info(db, a.assigned_sales_id)
        vehicle = db.query(Vehicle).filter(Vehicle.id == a.vehicle_id).first()
        results.append({
            "id": a.id,
            "vehicle": {
                "id": vehicle.id if vehicle else "",
                "brand": vehicle.brand if vehicle else "",
                "model": vehicle.model if vehicle else "",
                "price": vehicle.final_valuation or vehicle.ai_valuation if vehicle else 0,
            },
            "customer_name": a.customer_name,
            "appointment_time": str(a.appointment_time),
            "sales": {"id": sales_info.get("id"), "name": sales_info.get("name")},
            "status": a.status,
        })
    
    return {"total": total, "appointments": results}