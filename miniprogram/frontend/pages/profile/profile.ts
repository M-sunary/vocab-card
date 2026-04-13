/**
 * 个人中心页面
 */
import { get } from '../../utils/request';

interface Stats {
  total: number;
  mastered: number;
  learning: number;
  new: number;
}

Page({
  data: {
    userInfo: null as any,
    stats: null as Stats | null,
    isLoggedIn: false
  },

  onLoad() {
    this.checkLogin();
  },

  onShow() {
    this.loadData();
  },

  /**
   * 检查登录状态
   */
  checkLogin() {
    const app = getApp();
    this.setData({
      isLoggedIn: app.globalData.isLoggedIn,
      userInfo: app.globalData.userInfo
    });
  },

  /**
   * 加载数据
   */
  async loadData() {
    const app = getApp();
    this.setData({
      isLoggedIn: app.globalData.isLoggedIn,
      userInfo: app.globalData.userInfo
    });

    if (app.globalData.isLoggedIn) {
      try {
        const stats = await get<Stats>('/api/learn/stats');
        this.setData({ stats });
      } catch (err) {
        console.error('加载统计失败', err);
      }
    }
  },

  /**
   * 登录
   */
  async login() {
    try {
      await getApp().login();
      this.loadData();
    } catch (err) {
      console.error('登录失败', err);
    }
  },

  /**
   * 退出登录
   */
  logout() {
    wx.showModal({
      title: '确认退出',
      content: '确定要退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          getApp().logout();
          this.setData({
            isLoggedIn: false,
            userInfo: null,
            stats: null
          });
        }
      }
    });
  },

  /**
   * 清除缓存
   */
  clearCache() {
    wx.showModal({
      title: '清除缓存',
      content: '确定要清除本地缓存吗？',
      success: (res) => {
        if (res.confirm) {
          wx.clearStorageSync();
          wx.showToast({
            title: '缓存已清除',
            icon: 'success'
          });
        }
      }
    });
  },

  /**
   * 关于
   */
  showAbout() {
    wx.showModal({
      title: 'VocabFlow',
      content: '版本 1.0.0\n\n一款帮助你高效学习英语词汇的小程序，基于 SM-2 间隔重复算法。',
      showCancel: false
    });
  }
});
