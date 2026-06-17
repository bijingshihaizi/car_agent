# app/models/notification.py
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text
from app.core.database import Base

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False)
    appointment_id = Column(String(36))
    recipient_phone = Column(String(20))
    message = Column(Text)
    status = Column(String(20), default="pending")  # pending/sent/failed
    created_at = Column(DateTime, default=datetime.utcnow)