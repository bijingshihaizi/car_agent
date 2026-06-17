"""
智能推荐/搜索 API 路由
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.models.vehicle import Vehicle
from app.services.recommendation_service import (
    search_vehicles,
    natural_language_search,
    get_similar_vehicles,
)
from app.schemas.recommendation import (
    NaturalSearchRequest,
    FilterResponse,
    NaturalSearchResponse,
    SimilarVehiclesResponse,
)

router = APIRouter(prefix="/search", tags=["🔍 智能推荐"])


@router.get("/vehicles",
    summary="条件筛选车辆",
    description="支持品牌、车型、颜色、年份、价格区间、里程、车况等级等多条件组合筛选，只返回已审核通过的车辆",
    response_model=FilterResponse)
def filter_vehicles(
    brand: Optional[str] = Query(None, description="品牌"),
    model: Optional[str] = Query(None, description="车型"),
    color: Optional[str] = Query(None, description="颜色"),
    min_year: Optional[int] = Query(None, description="最少年份"),
    max_year: Optional[int] = Query(None, description="最多年份"),
    min_price: Optional[float] = Query(None, description="最低价格(元)"),
    max_price: Optional[float] = Query(None, description="最高价格(元)"),
    max_mileage: Optional[int] = Query(None, description="最大里程(km)"),
    condition_grade: Optional[str] = Query(None, description="车况等级 A/B/C/D"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return search_vehicles(
        db=db,
        brand=brand,
        model=model,
        color=color,
        min_year=min_year,
        max_year=max_year,
        min_price=min_price,
        max_price=max_price,
        max_mileage=max_mileage,
        condition_grade=condition_grade,
        limit=limit,
        offset=offset,
    )


@router.post("/natural",
    summary="自然语言搜索",
    description='用大白话搜索车辆，例如"5万以内的白色宝马"、"2015年后的奔驰"',
    response_model=NaturalSearchResponse)
def natural_search(
    request: NaturalSearchRequest,
    db: Session = Depends(get_db),
):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="搜索内容不能为空")
    return natural_language_search(
        db=db,
        user_input=request.query,
        limit=request.limit,
    )


@router.get("/similar/{vehicle_id}",
    summary="相似车型推荐",
    description="根据当前车辆的品牌和价格区间推荐相似车辆",
    response_model=SimilarVehiclesResponse)
def similar_vehicles(
    vehicle_id: str,
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    # 检查车辆是否存在
    vehicle_exists = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle_exists:
        raise HTTPException(status_code=404, detail="车辆未找到")
    
    vehicles = get_similar_vehicles(db, vehicle_id, limit)
    return {
        "vehicle_id": vehicle_id,
        "count": len(vehicles),
        "similar_vehicles": vehicles,
    }