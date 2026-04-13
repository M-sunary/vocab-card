/**
 * SM-2 间隔重复算法
 */

// 学习质量
export enum Quality {
  AGAIN = 0,  // 完全不记得
  HARD = 1,   // 困难
  GOOD = 2,   // 正确
  EASY = 3    // 简单
}

interface SM2Result {
  repetitions: number;
  easeFactor: number;
  interval: number;
  nextReview: Date;
}

/**
 * 计算下次复习时间
 */
export function calculateSM2(
  quality: Quality,
  repetitions: number,
  easeFactor: number,
  interval: number
): SM2Result {
  const minEF = 1.3;
  let newReps: number;
  let newEF: number;
  let newInterval: number;

  if (quality >= Quality.GOOD) {
    // 回答正确
    if (repetitions === 0) {
      newInterval = 1;
    } else if (repetitions === 1) {
      newInterval = 6;
    } else {
      newInterval = Math.round(interval * easeFactor);
    }

    newReps = repetitions + 1;
    newEF = easeFactor + (0.1 - (3 - quality) * (0.08 + (3 - quality) * 0.02));
    newEF = Math.max(minEF, newEF);
  } else {
    // 回答错误
    newReps = 0;
    newInterval = 1;
    newEF = Math.max(minEF, easeFactor - 0.2);
  }

  // 计算下次复习日期
  const nextReview = new Date();
  nextReview.setDate(nextReview.getDate() + newInterval);

  return {
    repetitions: newReps,
    easeFactor: newEF,
    interval: newInterval,
    nextReview
  };
}

/**
 * 获取学习状态
 */
export function getLearningStatus(repetitions: number, interval: number): string {
  if (repetitions === 0 && interval === 0) {
    return 'new';
  } else if (repetitions >= 3 && interval >= 21) {
    return 'mastered';
  } else {
    return 'learning';
  }
}
