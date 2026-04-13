"""
数据模型定义
"""
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, List


@dataclass
class Vocabulary:
    """词汇数据模型"""
    id: Optional[int]
    word: str                    # 英文单词/短语
    phonetic: str                # 音标
    meaning: str                 # 中文含义
    example: str                 # 例句
    scene: str                   # 所属场景
    week: int                    # 所属周次(1-12)
    status: str = 'new'          # 状态: new/learning/reviewing/mastered
    ease_factor: float = 2.5     # 难度因子
    interval: int = 0            # 复习间隔(天)
    repetitions: int = 0         # 连续正确次数
    next_review: Optional[date] = None
    last_review: Optional[date] = None

    @classmethod
    def from_dict(cls, data: dict) -> 'Vocabulary':
        """从字典创建实例"""
        return cls(
            id=data.get('id'),
            word=data.get('word', ''),
            phonetic=data.get('phonetic', ''),
            meaning=data.get('meaning', ''),
            example=data.get('example', ''),
            scene=data.get('scene', ''),
            week=data.get('week', 1),
            status=data.get('status', 'new'),
            ease_factor=data.get('ease_factor', 2.5),
            interval=data.get('interval', 0),
            repetitions=data.get('repetitions', 0),
            next_review=cls._parse_date(data.get('next_review')),
            last_review=cls._parse_date(data.get('last_review'))
        )

    @staticmethod
    def _parse_date(value) -> Optional[date]:
        """解析日期"""
        if value is None:
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            try:
                return datetime.strptime(value, '%Y-%m-%d').date()
            except ValueError:
                return None
        return None

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'word': self.word,
            'phonetic': self.phonetic,
            'meaning': self.meaning,
            'example': self.example,
            'scene': self.scene,
            'week': self.week,
            'status': self.status,
            'ease_factor': self.ease_factor,
            'interval': self.interval,
            'repetitions': self.repetitions,
            'next_review': self.next_review.isoformat() if self.next_review else None,
            'last_review': self.last_review.isoformat() if self.last_review else None
        }


@dataclass
class ReviewLog:
    """复习记录"""
    id: Optional[int]
    vocab_id: int
    quality: int                 # 回忆质量(1-5)
    reviewed_at: datetime

    @classmethod
    def from_dict(cls, data: dict) -> 'ReviewLog':
        """从字典创建实例"""
        reviewed_at = data.get('reviewed_at')
        if isinstance(reviewed_at, str):
            reviewed_at = datetime.fromisoformat(reviewed_at)
        return cls(
            id=data.get('id'),
            vocab_id=data.get('vocab_id'),
            quality=data.get('quality'),
            reviewed_at=reviewed_at or datetime.now()
        )


@dataclass
class ConversationLine:
    """对话行数据模型"""
    id: Optional[int]
    conversation_id: Optional[int]
    line_order: int
    role: str                           # 'A' 或 'B'
    english: str                        # 英文内容
    chinese: str                        # 中文翻译
    key_words: List[str] = field(default_factory=list)      # 关键词汇
    blank_positions: List[int] = field(default_factory=list)  # 填空位置

    @classmethod
    def from_dict(cls, data: dict, conversation_id: int = None, line_order: int = 0) -> 'ConversationLine':
        """从字典创建实例"""
        return cls(
            id=data.get('id'),
            conversation_id=conversation_id or data.get('conversation_id'),
            line_order=line_order,
            role=data.get('role', 'A'),
            english=data.get('english', ''),
            chinese=data.get('chinese', ''),
            key_words=data.get('key_words', []),
            blank_positions=data.get('blank_positions', [])
        )


@dataclass
class Conversation:
    """对话数据模型"""
    id: Optional[int]
    scene: str
    title: str
    difficulty: int                     # 1=简单, 2=中等, 3=困难
    lines: List[ConversationLine] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> 'Conversation':
        """从字典创建实例"""
        lines = [
            ConversationLine.from_dict(line, line_order=i)
            for i, line in enumerate(data.get('lines', []))
        ]
        return cls(
            id=data.get('id'),
            scene=data.get('scene', ''),
            title=data.get('title', ''),
            difficulty=data.get('difficulty', 1),
            lines=lines
        )


@dataclass
class ConversationProgress:
    """对话训练进度"""
    id: Optional[int]
    conversation_id: int
    mode: str                           # 'fill_blank', 'role_play', 'translate'
    score: int
    attempts: int
    completed_at: Optional[datetime]

    @classmethod
    def from_dict(cls, data: dict) -> 'ConversationProgress':
        """从字典创建实例"""
        completed_at = data.get('completed_at')
        if isinstance(completed_at, str):
            completed_at = datetime.fromisoformat(completed_at)
        return cls(
            id=data.get('id'),
            conversation_id=data.get('conversation_id'),
            mode=data.get('mode', 'fill_blank'),
            score=data.get('score', 0),
            attempts=data.get('attempts', 0),
            completed_at=completed_at
        )
