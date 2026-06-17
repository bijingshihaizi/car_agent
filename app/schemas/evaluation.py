"""车辆评估相关模型"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List


class MediaFile(BaseModel):
    """媒体文件"""
    file_url: str = ""
    media_type: str = "image"
    image_base64: Optional[str] = None
    angle: Optional[str] = None


class EvaluationRequest(BaseModel):
    """启动评估请求"""
    vin: str = Field(..., description="车架号")
    media_files: List[Dict[str, str]] = Field(..., description="媒体文件列表")


class ReviewRequest(BaseModel):
    """提交审核请求"""
    action: str = Field(..., description="approved 或 rejected")
    comment: Optional[str] = Field(None, description="审核意见")
    reviewer_id: Optional[str] = None
    modified_data: Optional[Dict[str, Any]] = Field(None, description="修改后的数据")


class EvaluationStartResponse(BaseModel):
    """评估启动响应"""
    task_id: str
    thread_id: str
    vehicle_db_id: str
    review_task_db_id: str
    status: str
    message: str
    ai_valuation: Optional[float] = None
    condition_grade: Optional[str] = None
    ai_report: Optional[dict] = None
    next_step: Optional[str] = None


class EvaluationStatusResponse(BaseModel):
    """评估状态响应"""
    thread_id: str
    current_step: str
    review_status: Optional[str] = None
    ai_valuation: Optional[float] = None
    condition_grade: Optional[str] = None
    next_step: str


class ReviewResponse(BaseModel):
    """审核结果响应"""
    thread_id: str
    action: str
    status: str
    current_step: Optional[str] = None
    final_valuation: Optional[float] = None
    final_condition_grade: Optional[str] = None