"""
车辆业务服务层
负责数据库的读写操作
"""
import uuid
import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.vehicle import Vehicle, VehicleMedia
from app.models.review import ReviewTask


def create_vehicle_from_evaluation(db: Session, state: dict) -> Vehicle:
    """
    从LangGraph的state创建车辆记录
    """
    vehicle = Vehicle(
        id=str(uuid.uuid4()),
        vin=state.get("vin", ""),
        brand=state.get("car_brand", "待确认"),
        model=state.get("car_model", "待确认"),
        year=state.get("car_year"),
        ai_condition_grade=state.get("condition_grade"),
        ai_valuation=state.get("ai_valuation"),
        ai_report=json.dumps(state.get("ai_report", {}), ensure_ascii=False),
        review_status=state.get("review_status", "pending"),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


def create_media_records(db: Session, vehicle_id: str, media_files: list) -> list:
    """
    创建媒体文件记录
    """
    records = []
    for media in media_files:
        record = VehicleMedia(
            id=str(uuid.uuid4()),
            vehicle_id=vehicle_id,
            media_type=media.get("media_type", "unknown"),
            file_url=media.get("file_url", ""),
            analysis_result=json.dumps({}, ensure_ascii=False),
            created_at=datetime.utcnow()
        )
        db.add(record)
        records.append(record)
    db.commit()
    return records


def create_review_task(db: Session, vehicle_id: str, state: dict) -> ReviewTask:
    """
    创建审核任务记录
    """
    task = ReviewTask(
        id=str(uuid.uuid4()),
        vehicle_id=vehicle_id,
        task_type="evaluation",
        status="pending",
        original_data=json.dumps({
            "ai_valuation": state.get("ai_valuation"),
            "condition_grade": state.get("condition_grade"),
            "ai_report": state.get("ai_report")
        }, ensure_ascii=False),
        created_at=datetime.utcnow()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_review_result(db: Session, task_id: str, review_data: dict):
    """
    更新审核结果
    """
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id).first()
    if task:
        task.status = review_data.get("action", "pending")
        task.comment = review_data.get("comment", "")
        task.modified_data = json.dumps(review_data.get("modified_data", {}), ensure_ascii=False)
        task.reviewed_at = datetime.utcnow()
        task.reviewer_id = review_data.get("reviewer_id", "system")
        
        # 同时更新车辆表的审核状态
        vehicle = db.query(Vehicle).filter(Vehicle.id == task.vehicle_id).first()
        if vehicle:
            if review_data.get("action") == "approved":
                vehicle.review_status = "approved"
                vehicle.final_valuation = review_data.get("modified_data", {}).get(
                    "final_valuation", vehicle.ai_valuation
                )
                vehicle.final_condition_grade = review_data.get("modified_data", {}).get(
                    "final_condition_grade", vehicle.ai_condition_grade
                )
            elif review_data.get("action") == "rejected":
                vehicle.review_status = "rejected"
            vehicle.updated_at = datetime.utcnow()
        
        db.commit()
    return task