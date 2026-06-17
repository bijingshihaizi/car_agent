import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Boolean
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(200), nullable=False)
    role = Column(String(20), nullable=False, default="customer")  # admin / sales / customer
    display_name = Column(String(50))
    phone = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SalesProfile(Base):
    __tablename__ = "sales_profiles"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, unique=True)
    specialty_brands = Column(String(200), default="")  # 逗号分隔: "宝马,奔驰,奥迪"
    max_appointments_per_day = Column(Integer, default=3)
    weight = Column(Integer, default=10)  # 分配权重，越高越优先
    
    # 工作时间（JSON格式）
    # {"monday": {"start": "09:00", "end": "18:00"}, ...}
    work_schedule = Column(String(500), default='{"monday":{"start":"09:00","end":"18:00"},"tuesday":{"start":"09:00","end":"18:00"},"wednesday":{"start":"09:00","end":"18:00"},"thursday":{"start":"09:00","end":"18:00"},"friday":{"start":"09:00","end":"18:00"}}')