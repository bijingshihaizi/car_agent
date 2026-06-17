import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class ReviewTask(Base):
    __tablename__ = "review_tasks"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    vehicle_id = Column(String(36), ForeignKey("vehicles.id"), nullable=False)
    task_type = Column(String(50), nullable=False)
    status = Column(String(20), default="pending", index=True)
    reviewer_id = Column(String(36), nullable=True)
    original_data = Column(Text, default="{}")  # 改成Text
    modified_data = Column(Text, default="{}")  # 改成Text
    comment = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关联
    vehicle = relationship("Vehicle", back_populates="reviews")