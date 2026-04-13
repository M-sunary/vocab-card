/**
 * VocabFlow 小程序入口
 */
import { request } from './utils/request';

App({
  globalData: {
    userInfo: null,
    token: null,
    isLoggedIn: false
  },

  onLaunch() {
    // 检查登录状态
    this.checkLoginStatus();
  },

  /**
   * 检查登录状态
   */
  checkLoginStatus() {
    const token = wx.getStorageSync('token');
    if (token) {
      this.globalData.token = token;
      this.globalData.isLoggedIn = true;
      this.getUserInfo();
    }
  },

  /**
   * 微信登录
   */
  login(): Promise<void> {
    return new Promise((resolve, reject) => {
      wx.login({
        success: async (res) => {
          if (res.code) {
            try {
              const result = await request({
                url: '/api/auth/login',
                method: 'POST',
                data: { code: res.code }
              });

              this.globalData.token = result.access_token;
              this.globalData.isLoggedIn = true;
              wx.setStorageSync('token', result.access_token);

              await this.getUserInfo();
              resolve();
            } catch (err) {
              reject(err);
            }
          } else {
            reject(new Error('登录失败'));
          }
        },
        fail: reject
      });
    });
  },

  /**
   * 获取用户信息
   */
  async getUserInfo() {
    try {
      const userInfo = await request({
        url: '/api/auth/me',
        method: 'GET'
      });
      this.globalData.userInfo = userInfo;
    } catch (err) {
      console.error('获取用户信息失败', err);
    }
  },

  /**
   * 退出登录
   */
  logout() {
    this.globalData.token = null;
    this.globalData.userInfo = null;
    this.globalData.isLoggedIn = false;
    wx.removeStorageSync('token');
  }
});
