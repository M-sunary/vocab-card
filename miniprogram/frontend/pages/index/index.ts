/**
 * 首页 Dashboard
 */
import { get } from '../../utils/request';

interface Stats {
  total: number;
  mastered: number;
  learning: number;
  new: number;
  due_today: number;
  reviewed_today: number;
}

interface SceneProgress {
  scene: string;
  total: number;
  mastered: number;
  learning: number;
}

Page({
  data: {
    stats: {
      total: 0,
      mastered: 0,
      learning: 0,
      new: 0,
      due_today: 0,
      reviewed_today: 0
    } as Stats,
    sceneProgress: [] as SceneProgress[],
    loading: true
  },

  onLoad() {
    this.checkLogin();
  },

  onShow() {
    if (getApp().globalData.isLoggedIn) {
      this.loadData();
    }
  },

  /**
   * 检查登录状态
   */
  async checkLogin() {
    const app = getApp();
    if (!app.globalData.isLoggedIn) {
      try {
        await app.login();
        this.loadData();
      } catch (err) {
        console.error('登录失败', err);
      }
    }
  },

  /**
   * 加载数据
   */
  async loadData() {
    this.setData({ loading: true });

    try {
      const [stats, sceneProgress] = await Promise.all([
        get<Stats>('/api/learn/stats'),
        get<SceneProgress[]>('/api/learn/scene-progress')
      ]);

      this.setData({
        stats,
        sceneProgress,
        loading: false
      });
    } catch (err) {
      console.error('加载数据失败', err);
      this.setData({ loading: false });
    }
  },

  /**
   * 开始学习
   */
  startLearning() {
    wx.switchTab({
      url: '/pages/learn/learn'
    });
  },

  /**
   * 下拉刷新
   */
  onPullDownRefresh() {
    this.loadData().then(() => {
      wx.stopPullDownRefresh();
    });
  },

  /**
   * 计算进度百分比
   */
  getProgress(mastered: number, learning: number, total: number): number {
    if (total === 0) return 0;
    return Math.round((mastered + learning) / total * 100);
  }
});
