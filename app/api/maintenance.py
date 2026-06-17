from fastapi import APIRouter, HTTPException
from typing import Optional

from app.services.maintenance_service import generate_maintenance_plan, ask_maintenance_question
from app.schemas.maintenance import (
    MaintenancePlanRequest,
    MaintenanceAskRequest,
    MaintenancePlanResponse,
    MaintenanceAskResponse,
)

router = APIRouter(prefix="/maintenance", tags=["🔧 售后保养"])


@router.post("/plan",
    summary="生成保养计划",
    description="根据车辆品牌、车型、年份、里程生成个性化保养计划",
    response_model=MaintenancePlanResponse)
def get_maintenance_plan(request: MaintenancePlanRequest):
    """根据车辆信息生成保养计划"""
    try:
        return generate_maintenance_plan(
            brand=request.brand,
            model=request.model,
            year=request.year,
            mileage=request.mileage,
            condition=request.condition,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask",
    summary="保养知识咨询",
    description="自然语言提问，例如'宝马1系8万公里需要做哪些保养'",
    response_model=MaintenanceAskResponse)
def ask_maintenance(request: MaintenanceAskRequest):
    """保养知识咨询（自然语言）"""
    try:
        answer = ask_maintenance_question(request.question, request.brand)
        return {"question": request.question, "answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plan/{vehicle_id}",
    summary="根据车辆ID生成保养计划",
    description="从数据库查询车辆信息后自动生成保养计划",
    response_model=MaintenancePlanResponse)
def get_plan_by_vehicle(vehicle_id: str):
    """根据数据库中的车辆ID生成保养计划"""
    from app.core.database import SessionLocal
    from app.models.vehicle import Vehicle

    db = SessionLocal()
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    db.close()

    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")

    return generate_maintenance_plan(
        brand=vehicle.brand or "未知",
        model=vehicle.model or "未知",
        year=vehicle.year,
        mileage=vehicle.mileage,
        condition=vehicle.final_condition_grade or vehicle.ai_condition_grade or "B",
    )