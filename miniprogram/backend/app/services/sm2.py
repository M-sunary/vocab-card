"""
SM-2 间隔重复算法
"""
from datetime import date, timedelta
from typing import Tuple


# 学习质量常量
QUALITY_AGAIN = 0  # 完全不记得
QUALITY_HARD = 1   # 困难
QUALITY_GOOD = 2   # 正确
QUALITY_EASY = 3   # 简单


def calculate_sm2(
    quality: int,
    repetitions: int,
    ease_factor: float,
    interval: int
) -> Tuple[int, float, int, date]:
    """
    SM-2 算法计算下次复习时间

    参数:
        quality: 回答质量 (0-3)
        repetitions: 当前连续正确次数
        ease_factor: 当前难度因子
        interval: 当前间隔天数

    返回:
        (new_repetitions, new_ease_factor, new_interval, next_review_date)
    """
    # 确保 ease_factor 不低于 1.3
    min_ef = 1.3

    if quality >= QUALITY_GOOD:
        # 回答正确
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = round(interval * ease_factor)

        new_repetitions = repetitions + 1

        # 更新难度因子
        new_ef = ease_factor + (0.1 - (3 - quality) * (0.08 + (3 - quality) * 0.02))
        new_ef = max(min_ef, new_ef)
    else:
        # 回答错误，重新开始
        new_repetitions = 0
        new_interval = 1
        new_ef = max(min_ef, ease_factor - 0.2)

    # 计算下次复习日期
    next_review = date.today() + timedelta(days=new_interval)

    return new_repetitions, new_ef, new_interval, next_review


def get_learning_status(repetitions: int, interval: int) -> str:
    """
    根据学习数据判断状态

    返回: 'new', 'learning', 'mastered'
    """
    if repetitions == 0 and interval == 0:
        return "new"
    elif repetitions >= 3 and interval >= 21:
        return "mastered"
    else:
        return "learning"
