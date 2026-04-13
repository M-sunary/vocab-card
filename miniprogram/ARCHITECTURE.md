# VocabFlow 微信小程序架构设计

## 一、现有功能分析

### 桌面端核心功能
1. **词汇学习**
   - 卡片翻转学习
   - 拼写练习（输入验证）
   - SM-2 间隔重复算法
   - 学习质量评判（Again/Hard/Good/Easy）

2. **学习统计 Dashboard**
   - 总词汇量、已掌握、学习中、未学习
   - 今日待复习、今日已复习
   - 各场景学习进度（双色进度条）

3. **错题集管理**
   - 自动记录错题
   - 手动移除错题
   - 错题复习模式

4. **对话训练**
   - 填空模式
   - 角色扮演模式
   - 完整翻译模式

5. **AI 词汇生成**
   - 多 LLM 提供商支持
   - 场景化词汇生成

6. **数据存储**
   - SQLite 本地存储
   - 词汇、学习记录、错题集、对话等

---

## 二、技术选型

### 后端
- **框架**: FastAPI (Python)
- **数据库**: MySQL / PostgreSQL
- **缓存**: Redis
- **认证**: JWT + 微信登录
- **部署**: Docker + Nginx

### 小程序前端
- **框架**: 原生微信小程序 (WXML + WXSS + TypeScript)
- **UI**: WeUI / 自定义组件
- **状态管理**: MobX-miniprogram
- **请求封装**: Promise 封装 wx.request

---

## 三、项目结构

```
miniprogram/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI 入口
│   │   ├── config.py          # 配置
│   │   ├── database.py        # 数据库连接
│   │   ├── models/            # 数据模型
│   │   │   ├── user.py
│   │   │   ├── vocabulary.py
│   │   │   ├── learning.py
│   │   │   └── wrong_answer.py
│   │   ├── schemas/           # Pydantic 模式
│   │   ├── api/               # API 路由
│   │   │   ├── auth.py
│   │   │   ├── vocabulary.py
│   │   │   ├── learning.py
│   │   │   └── statistics.py
│   │   ├── services/          # 业务逻辑
│   │   │   ├── sm2.py         # SM-2 算法
│   │   │   └── ai_generate.py # AI 生成
│   │   └── utils/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                   # 小程序前端
│   ├── app.json               # 小程序配置
│   ├── app.ts                 # 全局逻辑
│   ├── app.wxss               # 全局样式
│   ├── pages/
│   │   ├── index/             # 首页 Dashboard
│   │   ├── learn/             # 学习页面
│   │   ├── wrong/             # 错题集
│   │   ├── conversation/      # 对话训练
│   │   └── profile/           # 个人中心
│   ├── components/            # 组件
│   │   ├── card/              # 卡片组件
│   │   ├── progress-bar/      # 进度条
│   │   └── stats-card/        # 统计卡片
│   ├── utils/
│   │   ├── request.ts         # 请求封装
│   │   ├── storage.ts         # 本地存储
│   │   └── sm2.ts             # SM-2 算法
│   ├── store/                 # 状态管理
│   └── assets/                # 静态资源
│
└── ARCHITECTURE.md            # 本文档
```

---

## 四、页面规划

### 1. 首页 (pages/index)
- 学习概览统计卡片
- 今日学习入口按钮
- 各场景进度列表
- 错题集预览

### 2. 学习页面 (pages/learn)
- 卡片展示（单词、音标、释义）
- 卡片翻转动画
- 拼写输入框
- 评判按钮组
- 学习进度指示

### 3. 错题集 (pages/wrong)
- 错题列表
- 滑动删除
- 错题复习入口

### 4. 对话训练 (pages/conversation)
- 场景选择
- 对话展示
- 输入/选择区域

### 5. 个人中心 (pages/profile)
- 用户信息
- 学习数据统计
- 设置项

---

## 五、数据库设计

### users 用户表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| openid | VARCHAR(64) | 微信 openid |
| nickname | VARCHAR(64) | 昵称 |
| avatar | VARCHAR(256) | 头像 |
| created_at | DATETIME | 创建时间 |

### vocabularies 词汇表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| word | VARCHAR(100) | 单词 |
| phonetic | VARCHAR(100) | 音标 |
| meaning | VARCHAR(500) | 释义 |
| example | TEXT | 例句 |
| scene | VARCHAR(50) | 场景 |
| week | INT | 周次 |

### user_vocabulary 用户词汇学习记录
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| vocab_id | INT | 词汇 ID |
| status | ENUM | new/learning/mastered |
| ease_factor | FLOAT | SM-2 难度因子 |
| interval | INT | 复习间隔(天) |
| repetitions | INT | 重复次数 |
| next_review | DATE | 下次复习日期 |
| last_review | DATETIME | 上次复习时间 |

### wrong_answers 错题集
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| vocab_id | INT | 词汇 ID |
| wrong_count | INT | 错误次数 |
| last_wrong_at | DATETIME | 最后错误时间 |
| is_resolved | BOOLEAN | 是否已解决 |

---

## 六、API 接口概览

### 认证
- `POST /api/auth/login` - 微信登录

### 词汇
- `GET /api/vocab/list` - 获取词汇列表
- `GET /api/vocab/due` - 获取待复习词汇
- `GET /api/vocab/scenes` - 获取场景列表

### 学习
- `POST /api/learn/review` - 提交复习结果
- `GET /api/learn/stats` - 获取学习统计
- `GET /api/learn/scene-progress` - 获取场景进度

### 错题集
- `GET /api/wrong/list` - 获取错题列表
- `POST /api/wrong/add` - 添加错题
- `DELETE /api/wrong/{id}` - 移除错题

---

## 七、开发计划

1. **Phase 1**: 后端 API 开发
2. **Phase 2**: 小程序基础框架
3. **Phase 3**: 首页 Dashboard
4. **Phase 4**: 核心学习功能
5. **Phase 5**: 错题集功能
6. **Phase 6**: 个人中心与设置
7. **Phase 7**: 测试与优化
