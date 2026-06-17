"""用户认证相关模型"""
from pydantic import BaseModel, Field
from typing import Optional, List


class RegisterRequest(BaseModel):
    """注册请求"""
    email: str = Field(..., description="邮箱")
    password: str = Field(..., description="密码")
    role: str = Field("customer", description="admin / sales / customer")
    display_name: Optional[str] = Field(None, description="显示名称")
    phone: Optional[str] = Field(None, description="手机号")


class LoginRequest(BaseModel):
    """登录请求"""
    email: str = Field(..., description="邮箱")
    password: str = Field(..., description="密码")


class UserResponse(BaseModel):
    """用户信息响应"""
    id: str
    email: str
    role: str
    display_name: Optional[str] = None
    phone: Optional[str] = None
    token: Optional[str] = None


class SalesProfileRequest(BaseModel):
    """销售档案请求"""
    user_id: str = Field(..., description="用户ID")
    specialty_brands: str = Field("", description="专长品牌，逗号分隔")
    max_per_day: int = Field(3, description="每日最大接单量")
    weight: int = Field(10, description="分配权重")
    work_schedule: Optional[dict] = Field(None, description="工作排班")


class SalesProfileResponse(BaseModel):
    """销售档案响应"""
    id: str
    user_id: str
    specialty_brands: list = []
    max_per_day: int
    weight: int
    work_schedule: dict = {}


class SalesListItem(BaseModel):
    """销售列表项"""
    id: str
    name: Optional[str] = None
    phone: Optional[str] = None
    specialty_brands: list = []
    weight: int = 10
    work_schedule: dict = {}