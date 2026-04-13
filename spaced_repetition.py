"""
间隔重复算法模块 (基于SM-2算法简化版)
"""
from datetime import date, timedelta
from models import Vocabulary


# 质量评分常量
QUALITY_HARD = 1      # 困难：完全不记得或错误
QUALITY_GOOD = 3      # 一般：有些犹豫但正确
QUALITY_EASY = 5      # 掌握：轻松正确


def calculate_next_review(vocab: Vocabulary, quality: int) -> tuple:
    """
    计算下次复习时间

    Args:
        vocab: 词汇对象
        quality: 回忆质量 (1=困难, 3=一般, 5=掌握)

    Returns:
        tuple: (new_interval, new_ease_factor, new_repetitions, new_status)
    """
    ease_factor = vocab.ease_factor
    repetitions = vocab.repetitions
    interval = vocab.interval

    if quality < 3:
        # 困难：重置复习进度，明天再复习
        new_interval = 1
        new_ease_factor = max(1.3, ease_factor - 0.2)
        new_repetitions = 0
        new_status = 'learning'
    else:
        # 一般或掌握
        if repetitions == 0:
            new_interval = 1  # 第一次正确：1天后
        elif repetitions == 1:
            new_interval = 3  # 第二次正确：3天后
        else:
            new_interval = round(interval * ease_factor)

        # 更新难度因子 (SM-2公式)
        new_ease_factor = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        new_ease_factor = max(1.3, new_ease_factor)

        new_repetitions = repetitions + 1

        # 更新状态
        if new_repetitions >= 5 and new_interval >= 21:
            new_status = 'mastered'
        elif new_repetitions >= 2:
            new_status = 'reviewing'
        else:
            new_status = 'learning'

    return (new_interval, new_ease_factor, new_repetitions, new_status)


def update_vocabulary_after_review(vocab: Vocabulary, quality: int) -> Vocabulary:
    """
    复习后更新词汇对象

    Args:
        vocab: 词汇对象
        quality: 回忆质量

    Returns:
        更新后的词汇对象
    """
    new_interval, new_ease_factor, new_repetitions, new_status = calculate_next_review(vocab, quality)

    vocab.interval = new_interval
    vocab.ease_factor = new_ease_factor
    vocab.repetitions = new_repetitions
    vocab.status = new_status
    vocab.last_review = date.today()
    vocab.next_review = date.today() + timedelta(days=new_interval)

    return vocab


def get_review_hint(vocab: Vocabulary) -> str:
    """
    获取复习提示信息

    Args:
        vocab: 词汇对象

    Returns:
        提示字符串
    """
    if vocab.next_review is None:
        return "新词汇"

    days_until = (vocab.next_review - date.today()).days

    if days_until < 0:
        return f"逾期 {-days_until} 天"
    elif days_until == 0:
        return "今日复习"
    elif days_until == 1:
        return "明天复习"
    else:
        return f"{days_until} 天后复习"


def get_status_label(status: str) -> str:
    """
    获取状态标签

    Args:
        status: 状态字符串

    Returns:
        中文标签
    """
    labels = {
        'new': '新学',
        'learning': '学习中',
        'reviewing': '复习中',
        'mastered': '已掌握'
    }
    return labels.get(status, status)


def get_quality_label(quality: int) -> str:
    """
    获取质量标签

    Args:
        quality: 质量评分

    Returns:
        中文标签
    """
    labels = {
        QUALITY_HARD: '困难',
        QUALITY_GOOD: '一般',
        QUALITY_EASY: '掌握'
    }
    return labels.get(quality, str(quality))
