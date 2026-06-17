"""售后保养相关模型"""
from pydantic import BaseModel, Field
from typing import Optional


class MaintenancePlanRequest(BaseModel):
    """保养计划请求"""
    brand: str = Field(..., description="品牌")
    model: str = Field(..., description="车型")
    year: Optional[int] = Field(None, description="年份")
    mileage: Optional[int] = Field(None, description="当前里程")
    condition: str = Field("B", description="车况等级")


class MaintenanceAskRequest(BaseModel):
    """保养咨询请求"""
    question: str = Field(..., description="保养问题")
    brand: Optional[str] = Field(None, description="品牌")


class MaintenanceItem(BaseModel):
    """保养项目"""
    item: str
    reason: Optional[str] = None
    estimated_cost: Optional[str] = None
    priority: Optional[str] = None
    due_at: Optional[str] = None


class MaintenancePlanResponse(BaseModel):
    """保养计划响应"""
    brand: str
    model: str
    year: Optional[int] = None
    mileage: Optional[int] = None
    knowledge_sources: int = 0
    urgent_items: list = []
    upcoming_items: list = []
    maintenance_schedule: Optional[str] = None
    total_estimated_cost: Optional[str] = None
    special_notes: list = []
    summary: Optional[str] = None


class MaintenanceAskResponse(BaseModel):
    """保养咨询响应"""
    question: str
    answer: str