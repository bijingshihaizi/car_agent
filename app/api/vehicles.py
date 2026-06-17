from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json

from app.core.database import get_db
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleListResponse, VehicleDetail

router = APIRouter(prefix="/vehicles", tags=["🚙 车辆管理"])


@router.get("",
    summary="车辆列表",
    description="分页查看所有车辆基本信息",
    response_model=VehicleListResponse)
def list_vehicles(db: Session = Depends(get_db), skip: int = 0, limit: int = 20):
    vehicles = db.query(Vehicle).offset(skip).limit(limit).all()
    return {
        "total": db.query(Vehicle).count(),
        "vehicles": [
            {
                "id": v.id,
                "vin": v.vin,
                "brand": v.brand,
                "model": v.model,
                "ai_valuation": v.ai_valuation,
                "final_valuation": v.final_valuation,
                "review_status": v.review_status,
                "created_at": str(v.created_at)
            }
            for v in vehicles
        ]
    }


@router.get("/{vehicle_id}",
    summary="车辆详情",
    description="查看某辆车的完整信息，包括AI评估报告和展台图",
    response_model=VehicleDetail)
def get_vehicle(vehicle_id: str, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆未找到")
    
    return {
        "id": vehicle.id,
        "vin": vehicle.vin,
        "brand": vehicle.brand,
        "model": vehicle.model,
        "year": vehicle.year,
        "external_color": vehicle.external_color,
        "mileage": vehicle.mileage,
        "showcase_images": json.loads(vehicle.showcase_images) if vehicle.showcase_images else [],
        "ai_condition_grade": vehicle.ai_condition_grade,
        "ai_valuation": vehicle.ai_valuation,
        "ai_report": json.loads(vehicle.ai_report) if vehicle.ai_report else {},
        "final_condition_grade": vehicle.final_condition_grade,
        "final_valuation": vehicle.final_valuation,
        "review_status": vehicle.review_status,
        "created_at": str(vehicle.created_at),
        "updated_at": str(vehicle.updated_at)
    }