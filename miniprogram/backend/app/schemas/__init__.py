"""
Pydantic 数据模式
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


# ============ 用户相关 ============
class WxLoginRequest(BaseModel):
    code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserInfo(BaseModel):
    id: int
    openid: str
    nickname: str
    avatar: str

    class Config:
        from_attributes = True


# ============ 词汇相关 ============
class VocabularyBase(BaseModel):
    word: str
    phonetic: Optional[str] = ""
    meaning: str
    example: Optional[str] = ""
    scene: Optional[str] = None
    week: Optional[int] = 1


class VocabularyResponse(VocabularyBase):
    id: int

    class Config:
        from_attributes = True


class VocabularyWithStatus(VocabularyResponse):
    """带学习状态的词汇"""
    status: str = "new"
    ease_factor: float = 2.5
    interval: int = 0
    repetitions: int = 0
    next_review: Optional[date] = None


# ============ 学习相关 ============
class LearningQuality(int, Enum):
    AGAIN = 0  # 完全不记得
    HARD = 1   # 记得但困难
    GOOD = 2   # 正确记得
    EASY = 3   # 太简单了


class ReviewRequest(BaseModel):
    vocab_id: int
    quality: LearningQuality
    is_spelling_correct: bool = True


class ReviewResponse(BaseModel):
    success: bool
    next_review: Optional[date] = None
    interval: int = 0
    status: str


# ============ 统计相关 ============
class LearningStats(BaseModel):
    total: int = 0
    mastered: int = 0
    learning: int = 0
    new: int = 0
    due_today: int = 0
    reviewed_today: int = 0


class SceneProgress(BaseModel):
    scene: str
    total: int
    mastered: int
    learning: int


# ============ 错题集相关 ============
class WrongAnswerResponse(BaseModel):
    id: int
    vocab_id: int
    word: str
    phonetic: str
    meaning: str
    scene: Optional[str]
    wrong_count: int
    last_wrong_at: datetime
    is_resolved: bool

    class Config:
        from_attributes = True


class AddWrongRequest(BaseModel):
    vocab_id: int
