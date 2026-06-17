import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class Appointment(Base):
    __tablename__ = "appointments"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    vehicle_id = Column(String(36), ForeignKey("vehicles.id"), nullable=False)
    customer_name = Column(String(50), nullable=False)
    customer_phone = Column(String(20), nullable=False)
    customer_remark = Column(String(200))
    appointment_time = Column(DateTime, nullable=False)
    assigned_sales_id = Column(String(36))
    status = Column(String(20), default="pending")  # pending/confirmed/completed/cancelled
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    vehicle = relationship("Vehicle")