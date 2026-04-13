"""
词汇相关 API
"""
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date

from ..database import get_db
from ..models import User, Vocabulary, UserVocabulary, LearningStatus
from ..schemas import VocabularyResponse, VocabularyWithStatus
from .auth import get_current_user

router = APIRouter(prefix="/vocab", tags=["词汇"])


def get_user_from_token(authorization: str = Header(...), db: Session = Depends(get_db)) -> User:
    """从请求头获取用户"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证格式")
    token = authorization[7:]
    return get_current_user(token, db)


@router.get("/list", response_model=List[VocabularyWithStatus])
async def get_vocabulary_list(
    scene: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """获取词汇列表（带学习状态）"""
    query = db.query(Vocabulary)

    if scene:
        query = query.filter(Vocabulary.scene == scene)

    vocabularies = query.offset(offset).limit(limit).all()

    # 获取用户学习记录
    vocab_ids = [v.id for v in vocabularies]
    user_records = db.query(UserVocabulary).filter(
        UserVocabulary.user_id == user.id,
        UserVocabulary.vocab_id.in_(vocab_ids)
    ).all()
    record_map = {r.vocab_id: r for r in user_records}

    # 组合结果
    result = []
    for vocab in vocabularies:
        record = record_map.get(vocab.id)
        item = VocabularyWithStatus(
            id=vocab.id,
            word=vocab.word,
            phonetic=vocab.phonetic,
            meaning=vocab.meaning,
            example=vocab.example,
            scene=vocab.scene,
            week=vocab.week,
            status=record.status.value if record else "new",
            ease_factor=record.ease_factor if record else 2.5,
            interval=record.interval if record else 0,
            repetitions=record.repetitions if record else 0,
            next_review=record.next_review if record else None
        )
        result.append(item)

    return result


@router.get("/due", response_model=List[VocabularyWithStatus])
async def get_due_vocabulary(
    limit: int = 50,
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """获取今日待复习词汇"""
    today = date.today()

    # 查询待复习的词汇
    query = db.query(Vocabulary, UserVocabulary).join(
        UserVocabulary,
        (Vocabulary.id == UserVocabulary.vocab_id) & (UserVocabulary.user_id == user.id)
    ).filter(
        UserVocabulary.next_review <= today
    ).limit(limit)

    result = []
    for vocab, record in query.all():
        item = VocabularyWithStatus(
            id=vocab.id,
            word=vocab.word,
            phonetic=vocab.phonetic,
            meaning=vocab.meaning,
            example=vocab.example,
            scene=vocab.scene,
            week=vocab.week,
            status=record.status.value,
            ease_factor=record.ease_factor,
            interval=record.interval,
            repetitions=record.repetitions,
            next_review=record.next_review
        )
        result.append(item)

    # 如果待复习不足，补充新词汇
    if len(result) < limit:
        learned_ids = [r.id for r in result]
        user_vocab_ids = db.query(UserVocabulary.vocab_id).filter(
            UserVocabulary.user_id == user.id
        ).subquery()

        new_vocabs = db.query(Vocabulary).filter(
            ~Vocabulary.id.in_(user_vocab_ids)
        ).limit(limit - len(result)).all()

        for vocab in new_vocabs:
            item = VocabularyWithStatus(
                id=vocab.id,
                word=vocab.word,
                phonetic=vocab.phonetic,
                meaning=vocab.meaning,
                example=vocab.example,
                scene=vocab.scene,
                week=vocab.week
            )
            result.append(item)

    return result


@router.get("/scenes")
async def get_scenes(db: Session = Depends(get_db)):
    """获取所有场景列表"""
    scenes = db.query(Vocabulary.scene).filter(
        Vocabulary.scene.isnot(None)
    ).distinct().all()
    return [s[0] for s in scenes if s[0]]
