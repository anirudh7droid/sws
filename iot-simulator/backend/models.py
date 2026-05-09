from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, Integer, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Device(Base):
    __tablename__ = "devices"

    id = Column(String(50), primary_key=True)
    sensor_type = Column(String(50), nullable=False)
    location = Column(String(100), nullable=False)
    status = Column(String(20), default="online")
    registered_at = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    total_readings = Column(Integer, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "sensor_type": self.sensor_type,
            "location": self.location,
            "status": self.status,
            "registered_at": self.registered_at.isoformat(),
            "last_seen": self.last_seen.isoformat(),
            "total_readings": self.total_readings,
        }


class Reading(Base):
    __tablename__ = "readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(50), nullable=False)
    sensor_type = Column(String(50), nullable=False)
    location = Column(String(100), nullable=False)
    value = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id,
            "sensor_type": self.sensor_type,
            "location": self.location,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
        }


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(50), nullable=False)
    sensor_type = Column(String(50), nullable=False)
    value = Column(Float, nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="warning")
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id,
            "sensor_type": self.sensor_type,
            "value": self.value,
            "message": self.message,
            "severity": self.severity,
            "resolved": self.resolved,
            "created_at": self.created_at.isoformat(),
        }
