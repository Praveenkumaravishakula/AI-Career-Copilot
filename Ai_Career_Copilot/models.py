from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(255), nullable=False)  # stores a hash, never the real password


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    target_role = Column(String(150), nullable=False)
    resume_text = Column(Text, nullable=False)
    result = Column(Text, nullable=False)  # JSON from the AI
    created_at = Column(DateTime, default=datetime.now)
