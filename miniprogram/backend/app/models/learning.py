"""
学习记录模型
"""
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Enum, func
from sqlalchemy.orm import relationship
import enum
from ..database import Base


class LearningStatus(str, enum.Enum):
    NEW = "new"
    LEARNING = "learning"
    MASTERED = "mastered"


class UserVocabulary(Base):
    """用户词汇学习记录"""
    __tablename__ = "user_vocabularies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    vocab_id = Column(Integer, ForeignKey("vocabularies.id"), nullable=False, index=True)

    # 学习状态
    status = Column(Enum(LearningStatus), default=LearningStatus.NEW)

    # SM-2 算法参数
    ease_factor = Column(Float, default=2.5)
    interval = Column(Integer, default=0)  # 间隔天数
    repetitions = Column(Integer, default=0)  # 连续正确次数

    # 复习时间
    next_review = Column(Date, nullable=True)
    last_review = Column(DateTime, nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联
    vocabulary = relationship("Vocabulary")


class WrongAnswer(Base):
    """错题集"""
    __tablename__ = "wrong_answers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    vocab_id = Column(Integer, ForeignKey("vocabularies.id"), nullable=False, index=True)

    wrong_count = Column(Integer, default=1)
    last_wrong_at = Column(DateTime, server_default=func.now())
    is_resolved = Column(Integer, default=0)  # 0: 未解决, 1: 已解决

    created_at = Column(DateTime, server_default=func.now())

    # 关联
    vocabulary = relationship("Vocabulary")
