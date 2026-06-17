import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
import json

# SQLite兼容：用JSON字符串代替JSONB
class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    vin = Column(String(17), unique=True, nullable=False, index=True)
    brand = Column(String(100))
    model = Column(String(200))
    year = Column(Integer)
    external_color = Column(String(50))
    mileage = Column(Integer)
    showcase_images = Column(Text, default="[]")  # JSON数组，存多个展台图URL
    
    # AI评估结果 - SQLite用Text存JSON字符串
    ai_condition_grade = Column(String(10))
    ai_valuation = Column(Float)
    ai_report = Column(Text, default="{}")  # 改成Text
    
    # 人工审核后的最终结果
    final_condition_grade = Column(String(10))
    final_valuation = Column(Float)
    review_status = Column(String(20), default="pending", index=True)
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联
    media = relationship("VehicleMedia", back_populates="vehicle", cascade="all, delete-orphan")
    reviews = relationship("ReviewTask", back_populates="vehicle", cascade="all, delete-orphan")


class VehicleMedia(Base):
    __tablename__ = "vehicle_media"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    vehicle_id = Column(String(36), ForeignKey("vehicles.id"), nullable=False)
    media_type = Column(String(20), nullable=False)
    file_url = Column(String(500), nullable=False)
    analysis_result = Column(Text, default="{}")  # 改成Text
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关联
    vehicle = relationship("Vehicle", back_populates="media")