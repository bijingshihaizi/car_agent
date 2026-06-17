from fastapi import APIRouter, Depends, HTTPException, Query
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.services.appointment_service import (
    create_appointment,
    get_appointment,
    update_appointment_status,
    list_appointments,
)
from app.schemas.appointment import (
    CreateAppointmentRequest,
    UpdateStatusRequest,
    AppointmentResponse,
    AppointmentDetail,
    AppointmentStatusResponse,
    AppointmentListResponse,
)

router = APIRouter(prefix="/appointments", tags=["📅 预约管理"])


@router.post("",
    summary="创建预约",
    description="客户选择车辆和预约时间，系统自动分配销售。需要登录Token",
    response_model=AppointmentResponse)
def create(
    request: CreateAppointmentRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """创建预约（任何登录用户均可创建）"""
    try:
        return create_appointment(
            db=db,
            vehicle_id=request.vehicle_id,
            customer_name=request.customer_name,
            customer_phone=request.customer_phone,
            appointment_time=request.appointment_time,
            customer_remark=request.customer_remark,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{appointment_id}",
    summary="查看预约详情",
    description="查看某个预约的完整信息",
    response_model=AppointmentDetail)
def get_detail(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """查看预约详情（需登录）"""
    result = get_appointment(db, appointment_id)
    if not result:
        raise HTTPException(status_code=404, detail="预约不存在")
    return result


@router.patch("/{appointment_id}",
    summary="更新预约状态",
    description="确认(confirmed)、完成(completed)或取消(cancelled)预约。销售只能操作分配给自己的预约",
    response_model=AppointmentStatusResponse)
def update_status(
    appointment_id: str,
    request: UpdateStatusRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """更新预约状态（权限由 service 层控制）"""
    try:
        return update_appointment_status(
            db, appointment_id, request.status,
            current_user=current_user
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("",
    summary="预约列表",
    description="支持按销售、状态、日期筛选。管理员看全部，销售只能看自己的",
    response_model=AppointmentListResponse)
def list_all(
    sales_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    limit: int = Query(20),
    offset: int = Query(0),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """预约列表（销售只能看到自己的，管理员看到全部）"""
    if current_user["role"] == "sales":
        sales_id = current_user["user_id"]
    return list_appointments(db, sales_id, status, date, limit, offset)