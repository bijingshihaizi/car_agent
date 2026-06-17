"""车辆管理相关模型"""
from pydantic import BaseModel
from typing import Optional, List, Any


class VehicleBrief(BaseModel):
    """车辆简要信息（列表用）"""
    id: str
    vin: str
    brand: Optional[str] = None
    model: Optional[str] = None
    ai_valuation: Optional[float] = None
    final_valuation: Optional[float] = None
    review_status: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


class VehicleListResponse(BaseModel):
    """车辆列表响应"""
    total: int
    vehicles: List[VehicleBrief]


class VehicleDetail(BaseModel):
    """车辆详情"""
    id: str
    vin: str
    brand: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    external_color: Optional[str] = None
    mileage: Optional[int] = None
    showcase_images: List[Any] = []
    ai_condition_grade: Optional[str] = None
    ai_valuation: Optional[float] = None
    ai_report: dict = {}
    final_condition_grade: Optional[str] = None
    final_valuation: Optional[float] = None
    review_status: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True