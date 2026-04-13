"""
词汇模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, func
from ..database import Base


class Vocabulary(Base):
    __tablename__ = "vocabularies"

    id = Column(Integer, primary_key=True, index=True)
    word = Column(String(100), nullable=False, index=True)
    phonetic = Column(String(100), default="")
    meaning = Column(String(500), nullable=False)
    example = Column(Text, default="")
    scene = Column(String(50), index=True)
    week = Column(Integer, default=1)
    created_at = Column(DateTime, server_default=func.now())
