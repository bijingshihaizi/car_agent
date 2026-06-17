"""智能搜索相关模型"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any


class NaturalSearchRequest(BaseModel):
    """自然语言搜索请求"""
    query: str = Field(..., description="用户自然语言描述")
    limit: int = Field(20, description="返回条数")


class VehicleItem(BaseModel):
    """搜索结果中的车辆条目"""
    id: str
    vin: str
    brand: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    color: Optional[str] = None
    mileage: Optional[int] = None
    showcase_images: List[Any] = []
    ai_valuation: Optional[float] = None
    final_valuation: Optional[float] = None
    ai_condition_grade: Optional[str] = None
    final_condition_grade: Optional[str] = None
    review_status: Optional[str] = None
    created_at: Optional[str] = None


class FilterResponse(BaseModel):
    """条件筛选响应"""
    total: int
    limit: int
    offset: int
    vehicles: List[VehicleItem]


class SearchIntent(BaseModel):
    """AI解析的搜索意图"""
    brand: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    min_year: Optional[int] = None
    max_price: Optional[float] = None
    min_price: Optional[float] = None
    max_mileage: Optional[int] = None
    condition_grade: Optional[str] = None
    keywords: List[str] = []
    search_summary: Optional[str] = None
    search_note: Optional[str] = None


class NaturalSearchResponse(BaseModel):
    """自然语言搜索响应"""
    intent: SearchIntent
    total: int
    limit: int
    offset: int
    vehicles: List[VehicleItem]


class SimilarVehiclesResponse(BaseModel):
    """相似车辆推荐响应"""
    vehicle_id: str
    count: int
    similar_vehicles: List[VehicleItem]