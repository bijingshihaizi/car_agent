"""预约管理相关模型"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CreateAppointmentRequest(BaseModel):
    """创建预约请求"""
    vehicle_id: str = Field(..., description="车辆ID")
    customer_name: str = Field(..., description="客户姓名")
    customer_phone: str = Field(..., description="客户电话")
    appointment_time: datetime = Field(..., description="预约时间")
    customer_remark: Optional[str] = Field(None, description="客户备注")


class UpdateStatusRequest(BaseModel):
    """更新预约状态请求"""
    status: str = Field(..., description="confirmed / completed / cancelled")


class SalesInfo(BaseModel):
    """销售信息"""
    id: str
    name: str
    phone: Optional[str] = None
    reason: Optional[str] = None


class AppointmentResponse(BaseModel):
    """预约响应"""
    id: str
    vehicle_id: str
    customer_name: str
    appointment_time: str
    assigned_sales: SalesInfo
    status: str


class AppointmentDetail(BaseModel):
    """预约详情"""
    id: str
    vehicle_id: str
    customer_name: str
    customer_phone: str
    customer_remark: Optional[str] = None
    appointment_time: str
    assigned_sales: dict
    status: str
    created_at: Optional[str] = None


class AppointmentListItem(BaseModel):
    """预约列表项"""
    id: str
    vehicle: dict
    customer_name: str
    appointment_time: str
    sales: dict
    status: str


class AppointmentListResponse(BaseModel):
    """预约列表响应"""
    total: int
    appointments: List[AppointmentListItem]


class AppointmentStatusResponse(BaseModel):
    """预约状态更新响应"""
    id: str
    status: str
    previous_status: str
    message: Optional[str] = None