/**
 * 网络请求封装
 */

// API 基础地址（开发环境）
const BASE_URL = 'http://localhost:8000';

interface RequestOptions {
  url: string;
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  data?: any;
  header?: Record<string, string>;
}

interface ApiResponse<T = any> {
  data: T;
  statusCode: number;
}

/**
 * 发送请求
 */
export function request<T = any>(options: RequestOptions): Promise<T> {
  return new Promise((resolve, reject) => {
    const token = wx.getStorageSync('token');
    const header: Record<string, string> = {
      'Content-Type': 'application/json',
      ...options.header
    };

    if (token) {
      header['Authorization'] = `Bearer ${token}`;
    }

    wx.request({
      url: `${BASE_URL}${options.url}`,
      method: options.method || 'GET',
      data: options.data,
      header,
      success: (res: any) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else if (res.statusCode === 401) {
          // token 过期，跳转登录
          wx.removeStorageSync('token');
          wx.showToast({
            title: '请重新登录',
            icon: 'none'
          });
          reject(new Error('认证失败'));
        } else {
          const message = res.data?.detail || '请求失败';
          wx.showToast({
            title: message,
            icon: 'none'
          });
          reject(new Error(message));
        }
      },
      fail: (err) => {
        wx.showToast({
          title: '网络错误',
          icon: 'none'
        });
        reject(err);
      }
    });
  });
}

/**
 * GET 请求
 */
export function get<T = any>(url: string, data?: any): Promise<T> {
  return request({ url, method: 'GET', data });
}

/**
 * POST 请求
 */
export function post<T = any>(url: string, data?: any): Promise<T> {
  return request({ url, method: 'POST', data });
}

/**
 * DELETE 请求
 */
export function del<T = any>(url: string): Promise<T> {
  return request({ url, method: 'DELETE' });
}
