"""
学习相关 API
"""
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from typing import List
from datetime import date, datetime

from ..database import get_db
from ..models import User, Vocabulary, UserVocabulary, WrongAnswer, LearningStatus
from ..schemas import (
    ReviewRequest, ReviewResponse, LearningStats, SceneProgress,
    WrongAnswerResponse, AddWrongRequest
)
from ..services.sm2 import calculate_sm2, get_learning_status, QUALITY_GOOD
from .auth import get_current_user

router = APIRouter(prefix="/learn", tags=["学习"])


def get_user_from_token(authorization: str = Header(...), db: Session = Depends(get_db)) -> User:
    """从请求头获取用户"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证格式")
    token = authorization[7:]
    return get_current_user(token, db)


@router.post("/review", response_model=ReviewResponse)
async def submit_review(
    request: ReviewRequest,
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """提交复习结果"""
    # 获取或创建学习记录
    record = db.query(UserVocabulary).filter(
        UserVocabulary.user_id == user.id,
        UserVocabulary.vocab_id == request.vocab_id
    ).first()

    if not record:
        record = UserVocabulary(
            user_id=user.id,
            vocab_id=request.vocab_id,
            status=LearningStatus.NEW,
            ease_factor=2.5,
            interval=0,
            repetitions=0
        )
        db.add(record)

    # 计算 SM-2
    new_reps, new_ef, new_interval, next_review = calculate_sm2(
        quality=request.quality.value,
        repetitions=record.repetitions,
        ease_factor=record.ease_factor,
        interval=record.interval
    )

    # 更新记录
    record.repetitions = new_reps
    record.ease_factor = new_ef
    record.interval = new_interval
    record.next_review = next_review
    record.last_review = datetime.now()
    record.status = LearningStatus(get_learning_status(new_reps, new_interval))

    # 如果拼写错误，记录到错题集
    if not request.is_spelling_correct:
        wrong = db.query(WrongAnswer).filter(
            WrongAnswer.user_id == user.id,
            WrongAnswer.vocab_id == request.vocab_id
        ).first()

        if wrong:
            wrong.wrong_count += 1
            wrong.last_wrong_at = datetime.now()
            wrong.is_resolved = 0
        else:
            wrong = WrongAnswer(
                user_id=user.id,
                vocab_id=request.vocab_id,
                wrong_count=1
            )
            db.add(wrong)

    db.commit()

    return ReviewResponse(
        success=True,
        next_review=next_review,
        interval=new_interval,
        status=record.status.value
    )


@router.get("/stats", response_model=LearningStats)
async def get_learning_stats(
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """获取学习统计"""
    today = date.today()

    # 总词汇数
    total = db.query(func.count(Vocabulary.id)).scalar()

    # 用户学习状态统计
    status_stats = db.query(
        UserVocabulary.status,
        func.count(UserVocabulary.id)
    ).filter(
        UserVocabulary.user_id == user.id
    ).group_by(UserVocabulary.status).all()

    status_map = {s.value: c for s, c in status_stats}
    mastered = status_map.get("mastered", 0)
    learning = status_map.get("learning", 0)
    new_count = total - mastered - learning

    # 今日待复习
    due_today = db.query(func.count(UserVocabulary.id)).filter(
        UserVocabulary.user_id == user.id,
        UserVocabulary.next_review <= today
    ).scalar()

    # 今日已复习
    reviewed_today = db.query(func.count(UserVocabulary.id)).filter(
        UserVocabulary.user_id == user.id,
        func.date(UserVocabulary.last_review) == today
    ).scalar()

    return LearningStats(
        total=total,
        mastered=mastered,
        learning=learning,
        new=new_count,
        due_today=due_today,
        reviewed_today=reviewed_today
    )


@router.get("/scene-progress", response_model=List[SceneProgress])
async def get_scene_progress(
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """获取各场景学习进度"""
    # 查询各场景统计
    results = db.query(
        Vocabulary.scene,
        func.count(Vocabulary.id).label("total"),
        func.sum(case(
            (UserVocabulary.status == LearningStatus.MASTERED, 1),
            else_=0
        )).label("mastered"),
        func.sum(case(
            (UserVocabulary.status == LearningStatus.LEARNING, 1),
            else_=0
        )).label("learning")
    ).outerjoin(
        UserVocabulary,
        (Vocabulary.id == UserVocabulary.vocab_id) & (UserVocabulary.user_id == user.id)
    ).filter(
        Vocabulary.scene.isnot(None)
    ).group_by(Vocabulary.scene).all()

    return [
        SceneProgress(
            scene=r.scene,
            total=r.total,
            mastered=r.mastered or 0,
            learning=r.learning or 0
        )
        for r in results
    ]


# ============ 错题集 API ============

@router.get("/wrong", response_model=List[WrongAnswerResponse])
async def get_wrong_answers(
    include_resolved: bool = False,
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """获取错题列表"""
    query = db.query(WrongAnswer, Vocabulary).join(
        Vocabulary, WrongAnswer.vocab_id == Vocabulary.id
    ).filter(WrongAnswer.user_id == user.id)

    if not include_resolved:
        query = query.filter(WrongAnswer.is_resolved == 0)

    query = query.order_by(WrongAnswer.last_wrong_at.desc())

    result = []
    for wrong, vocab in query.all():
        item = WrongAnswerResponse(
            id=wrong.id,
            vocab_id=vocab.id,
            word=vocab.word,
            phonetic=vocab.phonetic,
            meaning=vocab.meaning,
            scene=vocab.scene,
            wrong_count=wrong.wrong_count,
            last_wrong_at=wrong.last_wrong_at,
            is_resolved=bool(wrong.is_resolved)
        )
        result.append(item)

    return result


@router.delete("/wrong/{wrong_id}")
async def remove_wrong_answer(
    wrong_id: int,
    user: User = Depends(get_user_from_token),
    db: Session = Depends(get_db)
):
    """移除错题（标记为已解决）"""
    wrong = db.query(WrongAnswer).filter(
        WrongAnswer.id == wrong_id,
        WrongAnswer.user_id == user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题不存在")

    wrong.is_resolved = 1
    db.commit()

    return {"success": True}
