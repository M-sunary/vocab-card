/**
 * 错题集页面
 */
import { get, del } from '../../utils/request';

interface WrongAnswer {
  id: number;
  vocab_id: number;
  word: string;
  phonetic: string;
  meaning: string;
  scene: string;
  wrong_count: number;
  is_resolved: boolean;
}

Page({
  data: {
    wrongList: [] as WrongAnswer[],
    showResolved: false,
    loading: true
  },

  onLoad() {
    this.loadWrongAnswers();
  },

  onShow() {
    this.loadWrongAnswers();
  },

  /**
   * 加载错题列表
   */
  async loadWrongAnswers() {
    this.setData({ loading: true });

    try {
      const wrongList = await get<WrongAnswer[]>(
        `/api/learn/wrong?include_resolved=${this.data.showResolved}`
      );

      this.setData({
        wrongList,
        loading: false
      });
    } catch (err) {
      console.error('加载错题失败', err);
      this.setData({ loading: false });
    }
  },

  /**
   * 切换显示已解决
   */
  toggleShowResolved() {
    this.setData({
      showResolved: !this.data.showResolved
    }, () => {
      this.loadWrongAnswers();
    });
  },

  /**
   * 删除错题
   */
  async removeWrong(e: any) {
    const { id } = e.currentTarget.dataset;

    wx.showModal({
      title: '确认移除',
      content: '确定要从错题集中移除这个词汇吗？',
      success: async (res) => {
        if (res.confirm) {
          try {
            await del(`/api/learn/wrong/${id}`);
            this.loadWrongAnswers();
            wx.showToast({
              title: '已移除',
              icon: 'success'
            });
          } catch (err) {
            console.error('移除失败', err);
          }
        }
      }
    });
  },

  /**
   * 下拉刷新
   */
  onPullDownRefresh() {
    this.loadWrongAnswers().then(() => {
      wx.stopPullDownRefresh();
    });
  }
});
