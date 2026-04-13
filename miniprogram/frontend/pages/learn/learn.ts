/**
 * 学习页面
 */
import { get, post } from '../../utils/request';
import { Quality } from '../../utils/sm2';

interface Vocabulary {
  id: number;
  word: string;
  phonetic: string;
  meaning: string;
  example: string;
  scene: string;
  status: string;
}

Page({
  data: {
    vocabularies: [] as Vocabulary[],
    currentIndex: 0,
    currentVocab: null as Vocabulary | null,
    isFlipped: false,
    showSpelling: false,
    spellingInput: '',
    spellingResult: null as boolean | null,
    loading: true,
    completed: false,
    stats: {
      correct: 0,
      wrong: 0
    }
  },

  onLoad() {
    this.loadVocabularies();
  },

  onShow() {
    // 页面显示时刷新数据
    if (this.data.completed) {
      this.loadVocabularies();
    }
  },

  /**
   * 加载词汇
   */
  async loadVocabularies() {
    this.setData({ loading: true, completed: false });

    try {
      const vocabularies = await get<Vocabulary[]>('/api/vocab/due?limit=20');

      if (vocabularies.length === 0) {
        this.setData({
          loading: false,
          completed: true,
          vocabularies: [],
          currentVocab: null
        });
        return;
      }

      this.setData({
        vocabularies,
        currentIndex: 0,
        currentVocab: vocabularies[0],
        loading: false,
        isFlipped: false,
        showSpelling: false,
        spellingInput: '',
        spellingResult: null,
        stats: { correct: 0, wrong: 0 }
      });
    } catch (err) {
      console.error('加载词汇失败', err);
      this.setData({ loading: false });
    }
  },

  /**
   * 翻转卡片
   */
  flipCard() {
    if (!this.data.showSpelling) {
      this.setData({ isFlipped: !this.data.isFlipped });
    }
  },

  /**
   * 开始拼写
   */
  startSpelling() {
    this.setData({
      showSpelling: true,
      isFlipped: true,
      spellingInput: '',
      spellingResult: null
    });
  },

  /**
   * 输入拼写
   */
  onSpellingInput(e: any) {
    this.setData({ spellingInput: e.detail.value });
  },

  /**
   * 提交拼写
   */
  submitSpelling() {
    const { currentVocab, spellingInput } = this.data;
    if (!currentVocab) return;

    const isCorrect = spellingInput.trim().toLowerCase() === currentVocab.word.toLowerCase();
    this.setData({ spellingResult: isCorrect });

    // 更新统计
    const stats = { ...this.data.stats };
    if (isCorrect) {
      stats.correct++;
    } else {
      stats.wrong++;
    }
    this.setData({ stats });
  },

  /**
   * 评判答案
   */
  async rateAnswer(e: any) {
    const quality = parseInt(e.currentTarget.dataset.quality) as Quality;
    const { currentVocab, spellingResult } = this.data;

    if (!currentVocab) return;

    try {
      await post('/api/learn/review', {
        vocab_id: currentVocab.id,
        quality,
        is_spelling_correct: spellingResult !== false
      });

      this.nextCard();
    } catch (err) {
      console.error('提交评判失败', err);
    }
  },

  /**
   * 下一张卡片
   */
  nextCard() {
    const { currentIndex, vocabularies } = this.data;
    const nextIndex = currentIndex + 1;

    if (nextIndex >= vocabularies.length) {
      // 学习完成
      this.setData({ completed: true });
      return;
    }

    this.setData({
      currentIndex: nextIndex,
      currentVocab: vocabularies[nextIndex],
      isFlipped: false,
      showSpelling: false,
      spellingInput: '',
      spellingResult: null
    });
  },

  /**
   * 重新学习
   */
  restart() {
    this.loadVocabularies();
  }
});
