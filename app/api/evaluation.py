from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session
import uuid
import json

from app.core.database import get_db
from app.agents.graph import graph_app
from app.agents.state import CarDealerState
from app.models import Vehicle
from app.services.vehicle_service import create_media_records, create_review_task
from app.schemas.evaluation import (
    EvaluationRequest, ReviewRequest,
    EvaluationStartResponse, EvaluationStatusResponse, ReviewResponse
)

router = APIRouter(prefix="/evaluations", tags=["🚗 车辆评估"])

@router.post("/start",
    summary="启动车辆AI评估",
    description="上传车辆照片，AI自动分析车况并估价，流程暂停等待人工审核",
    response_model=EvaluationStartResponse)
def start_evaluation(request: EvaluationRequest, db: Session = Depends(get_db)):
    task_id = str(uuid.uuid4())
    thread_id = f"eval-{task_id}"
    
    # 检查 VIN 是否已存在
    vehicle = db.query(Vehicle).filter(Vehicle.vin == request.vin).first()
    if not vehicle:
        vehicle = Vehicle(
            id=str(uuid.uuid4()),
            vin=request.vin,
            review_status="processing",
        )
        db.add(vehicle)
        db.commit()
        db.refresh(vehicle)
    else:
        # 已存在，更新状态为 processing
        vehicle.review_status = "processing"
        db.commit()
        db.refresh(vehicle)
    
    create_media_records(db, vehicle.id, request.media_files)
    
    initial_state: CarDealerState = {
        "task_id": task_id,
        "session_id": thread_id,
        "vin": request.vin,
        "media_files": request.media_files,
        "vehicle_db_id": vehicle.id,
        "current_step": "init",
        "next_action": "continue"
    }
    
    config = {"configurable": {"thread_id": thread_id}}
    result = graph_app.invoke(initial_state, config)
    
    vehicle.ai_condition_grade = result.get("condition_grade")
    vehicle.ai_valuation = result.get("ai_valuation")
    vehicle.ai_report = json.dumps(result.get("ai_report", {}), ensure_ascii=False)
    vehicle.review_status = "pending_ai_review"
    db.commit()
    
    review_task = create_review_task(db, vehicle.id, result)
    snapshot = graph_app.get_state(config)
    
    return {
        "task_id": task_id,
        "thread_id": thread_id,
        "vehicle_db_id": vehicle.id,
        "review_task_db_id": review_task.id,
        "status": "pending_review",
        "message": "评估已完成，等待人工审核",
        "ai_valuation": result.get("ai_valuation"),
        "condition_grade": result.get("condition_grade"),
        "ai_report": result.get("ai_report"),
        "next_step": str(snapshot.next) if snapshot.next else None
    }


@router.get("/{thread_id}/status",
    summary="查询评估状态",
    description="查看评估任务当前进度和AI结果",
    response_model=EvaluationStartResponse)
def get_evaluation_status(thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    try:
        snapshot = graph_app.get_state(config)
        state = snapshot.values
        return {
            "thread_id": thread_id,
            "current_step": state.get("current_step", "unknown"),
            "review_status": state.get("review_status"),
            "ai_valuation": state.get("ai_valuation"),
            "condition_grade": state.get("condition_grade"),
            "next_step": "finished" if snapshot.next is None else str(snapshot.next)
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"任务未找到: {str(e)}")


@router.post("/{thread_id}/review",
    summary="提交人工审核结果",
    description="审核员对AI评估进行通过(approved)或驳回(rejected)",
    response_model=EvaluationStartResponse)
def submit_review(thread_id: str, review: ReviewRequest, db: Session = Depends(get_db)):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph_app.get_state(config)
    
    if snapshot.next is None:
        raise HTTPException(status_code=400, detail="任务已结束，无需审核")
    if "human_review" not in str(snapshot.next):
        raise HTTPException(status_code=400, detail="当前不在审核阶段")
    
    if review.action == "approved":
        update_data = {
            "review_status": "approved",
            "review_comment": review.comment or "审核通过",
            "final_valuation": review.modified_data.get("final_valuation") if review.modified_data else snapshot.values.get("ai_valuation"),
            "final_condition_grade": review.modified_data.get("final_condition_grade") if review.modified_data else snapshot.values.get("condition_grade"),
            "next_action": "continue"
        }
    elif review.action == "rejected":
        update_data = {
            "review_status": "rejected",
            "review_comment": review.comment or "驳回修改",
            "next_action": "wait_review"
        }
        if review.modified_data:
            update_data.update(review.modified_data)
    else:
        raise HTTPException(status_code=400, detail="action必须是 approved 或 rejected")
    
    graph_app.update_state(config, update_data)
    result = graph_app.invoke(None, config)
    
    vehicle_db_id = snapshot.values.get("vehicle_db_id")
    if vehicle_db_id:
        vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_db_id).first()
        if vehicle:
            if review.action == "approved":
                vehicle.review_status = "approved"
                vehicle.final_valuation = update_data.get("final_valuation")
                vehicle.final_condition_grade = update_data.get("final_condition_grade")
            else:
                vehicle.review_status = "rejected"
            db.commit()
    
    return {
        "thread_id": thread_id,
        "action": review.action,
        "status": "completed" if review.action == "approved" else "re_evaluating",
        "current_step": result.get("current_step"),
        "final_valuation": result.get("final_valuation"),
        "final_condition_grade": result.get("final_condition_grade")
    }