from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from database import Base
import uuid
from datetime import datetime

class ChatSession(Base):
    __tablename__ = "sessions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, index=True)
    title = Column(String)
    created_at = Column(DateTime, default=datetime.now)

class ChatMessage(Base):
    __tablename__ = "messages"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("sessions.id"))
    role = Column(String)
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.now)