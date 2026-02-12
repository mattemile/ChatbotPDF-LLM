import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from .database import Base

#random uuid
def generate_uuid() -> str:
    return str(uuid.uuid4())


class Session(Base):
    """sessione utente chat."""
    __tablename__ = "sessions"

    session_id = Column(String(36), primary_key=True, default=generate_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)

    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")
    files = relationship("UploadedPDF", back_populates="session", cascade="all, delete-orphan")


class UploadedPDF(Base):
    """Metadata PDF"""
    __tablename__ = "uploaded_pdfs"

    pdf_id = Column(String(36), primary_key=True, default=generate_uuid)
    session_id = Column(String(36), ForeignKey("sessions.session_id"), nullable=False)
    name = Column(String(255), nullable=False)
    filepath = Column(Text, nullable=False)
    pages = Column(Integer, default=0)
    chunks = Column(Integer, default=0)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("Session", back_populates="files")


class ChatMessage(Base):
    """Messaggio della chat."""
    __tablename__ = "chat_messages"

    message_id = Column(String(36), primary_key=True, default=generate_uuid)
    session_id = Column(String(36), ForeignKey("sessions.session_id"), nullable=False)
    role = Column(String(20), nullable=False)  # "user" or "historu"
    content = Column(Text, nullable=False)
    sources = Column(JSON, default=list)
    cached = Column(String(5), default="false")
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("Session", back_populates="messages")
