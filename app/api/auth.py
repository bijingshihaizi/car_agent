from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.user_service import (
    register_user,
    login_user,
    create_sales_profile,
    get_all_sales,
    create_simple_token,
)
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    SalesProfileRequest,
    UserResponse,
    SalesProfileResponse,
    SalesListItem,
)

router = APIRouter(prefix="/auth", tags=["👤 用户认证"])


@router.post("/register",
    summary="用户注册",
    description="邮箱注册，支持admin、sales、customer三种角色",
    response_model=UserResponse)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    try:
        user = register_user(
            db, request.email, request.password,
            request.role, request.display_name, request.phone
        )
        token = create_simple_token(user["id"], user["role"])
        return {**user, "token": token}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login",
    summary="用户登录",
    description="邮箱+密码登录，返回Token",
    response_model=UserResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    try:
        user = login_user(db, request.email, request.password)
        token = create_simple_token(user["id"], user["role"])
        return {**user, "token": token}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/sales/profile",
    summary="设置销售档案",
    description="配置销售专长品牌、每日最大接单量、分配权重、工作排班",
    response_model=SalesProfileResponse)
def set_sales_profile(request: SalesProfileRequest, db: Session = Depends(get_db)):
    return create_sales_profile(
        db, request.user_id, request.specialty_brands,
        request.max_per_day, request.weight, request.work_schedule
    )


@router.get("/sales",
    summary="销售列表",
    description="查看所有活跃销售及其档案",
    response_model=list[SalesListItem])
def list_sales(db: Session = Depends(get_db)):
    return get_all_sales(db)