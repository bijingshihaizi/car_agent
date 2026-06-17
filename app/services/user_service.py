import uuid
import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User, SalesProfile
import base64


def hash_password(password: str) -> str:
    """简单密码哈希（生产环境建议用 bcrypt）"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed


def register_user(
    db: Session,
    email: str,
    password: str,
    role: str = "customer",
    display_name: Optional[str] = None,
    phone: Optional[str] = None,
) -> dict:
    """注册用户"""
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise ValueError("邮箱已被注册")
    
    user = User(
        id=str(uuid.uuid4()),
        email=email,
        hashed_password=hash_password(password),
        role=role,
        display_name=display_name or email.split("@")[0],
        phone=phone,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "display_name": user.display_name,
    }


def login_user(db: Session, email: str, password: str) -> dict:
    """登录验证"""
    user = db.query(User).filter(User.email == email, User.is_active == True).first()
    if not user or not verify_password(password, user.hashed_password):
        raise ValueError("邮箱或密码错误")
    
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "display_name": user.display_name,
        "phone": user.phone,
    }


def create_sales_profile(
    db: Session,
    user_id: str,
    specialty_brands: str = "",
    max_per_day: int = 3,
    weight: int = 10,
    work_schedule: Optional[dict] = None,
) -> dict:
    """创建或更新销售档案"""
    profile = db.query(SalesProfile).filter(SalesProfile.user_id == user_id).first()
    
    if not profile:
        profile = SalesProfile(
            id=str(uuid.uuid4()),
            user_id=user_id,
        )
        db.add(profile)
    
    profile.specialty_brands = specialty_brands
    profile.max_appointments_per_day = max_per_day
    profile.weight = weight
    if work_schedule:
        profile.work_schedule = json.dumps(work_schedule, ensure_ascii=False)
    
    db.commit()
    db.refresh(profile)
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "specialty_brands": profile.specialty_brands.split(",") if profile.specialty_brands else [],
        "max_per_day": profile.max_appointments_per_day,
        "weight": profile.weight,
        "work_schedule": json.loads(profile.work_schedule) if profile.work_schedule else {},
    }


def get_all_sales(db: Session) -> list:
    """获取所有销售"""
    sales_users = db.query(User).filter(User.role == "sales", User.is_active == True).all()
    results = []
    for user in sales_users:
        profile = db.query(SalesProfile).filter(SalesProfile.user_id == user.id).first()
        results.append({
            "id": user.id,
            "name": user.display_name,
            "phone": user.phone,
            "specialty_brands": profile.specialty_brands.split(",") if profile and profile.specialty_brands else [],
            "weight": profile.weight if profile else 10,
            "work_schedule": json.loads(profile.work_schedule) if profile and profile.work_schedule else {},
        })
    return results


def create_simple_token(user_id: str, role: str) -> str:
    payload = json.dumps({"user_id": user_id, "role": role})
    return base64.b64encode(payload.encode()).decode()

def decode_simple_token(token: str) -> dict:
    try:
        return json.loads(base64.b64decode(token.encode()).decode())
    except:
        return {}