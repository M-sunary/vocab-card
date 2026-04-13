# VocabFlow 微信小程序部署手册

> 本手册面向新手，将详细介绍如何从零开始部署 VocabFlow 微信小程序。

---

## 目录

1. [准备工作](#一准备工作)
2. [注册微信小程序](#二注册微信小程序)
3. [安装开发工具](#三安装开发工具)
4. [部署后端服务](#四部署后端服务)
5. [配置小程序前端](#五配置小程序前端)
6. [本地测试](#六本地测试)
7. [正式发布](#七正式发布)
8. [常见问题](#八常见问题)

---

## 一、准备工作

### 1.1 你需要准备

| 项目 | 说明 |
|------|------|
| 一台电脑 | Windows / macOS / Linux 均可 |
| 手机号 | 用于注册微信小程序 |
| 邮箱 | 用于注册微信小程序（未注册过公众平台的邮箱） |
| 服务器 | 用于部署后端（可选，本地测试可不需要） |

### 1.2 需要安装的软件

1. **Python 3.9+** - 后端运行环境
2. **MySQL 8.0+** - 数据库
3. **微信开发者工具** - 小程序开发调试
4. **VS Code**（推荐）- 代码编辑器

---

## 二、注册微信小程序

### 2.1 注册账号

1. 打开浏览器，访问 [微信公众平台](https://mp.weixin.qq.com/)

2. 点击右上角 **「立即注册」**

3. 选择账号类型：**「小程序」**

4. 填写邮箱和密码（邮箱必须未注册过微信公众平台）

5. 登录邮箱，点击激活链接

6. 选择主体类型：
   - 个人开发选择 **「个人」**
   - 填写身份证信息并完成验证

### 2.2 获取 AppID 和 AppSecret

1. 登录 [微信公众平台](https://mp.weixin.qq.com/)

2. 左侧菜单找到 **「开发」→「开发管理」**

3. 点击 **「开发设置」** 标签页

4. 记录以下信息（非常重要！）：
   ```
   AppID(小程序ID): wx1234567890abcdef
   AppSecret(小程序密钥): 点击「重置」获取，只显示一次，请妥善保存！
   ```

### 2.3 配置服务器域名（正式发布时需要）

> 本地开发测试时可跳过此步骤

1. 在「开发设置」页面找到 **「服务器域名」**

2. 点击 **「修改」**，添加你的服务器域名：
   ```
   request合法域名: https://your-domain.com
   ```

---

## 三、安装开发工具

### 3.1 安装 Python

**macOS:**
```bash
# 使用 Homebrew 安装
brew install python@3.11

# 验证安装
python3 --version
```

**Windows:**
1. 下载 [Python 官方安装包](https://www.python.org/downloads/)
2. 运行安装程序，**勾选「Add Python to PATH」**
3. 打开命令提示符，输入 `python --version` 验证

### 3.2 安装 MySQL

**macOS:**
```bash
# 使用 Homebrew 安装
brew install mysql

# 启动 MySQL
brew services start mysql

# 设置 root 密码
mysql_secure_installation
```

**Windows:**
1. 下载 [MySQL Installer](https://dev.mysql.com/downloads/installer/)
2. 运行安装程序，选择「Developer Default」
3. 设置 root 密码（记住这个密码！）

### 3.3 安装微信开发者工具

1. 访问 [微信开发者工具下载页](https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html)

2. 下载对应系统版本（稳定版）

3. 安装并打开，使用微信扫码登录

---

## 四、部署后端服务

### 4.1 创建数据库

1. 打开终端（macOS）或命令提示符（Windows）

2. 登录 MySQL：
   ```bash
   mysql -u root -p
   # 输入你设置的 root 密码
   ```

3. 创建数据库：
   ```sql
   CREATE DATABASE vocabflow CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

   -- 创建专用用户（可选但推荐）
   CREATE USER 'vocabflow'@'localhost' IDENTIFIED BY 'your_password_here';
   GRANT ALL PRIVILEGES ON vocabflow.* TO 'vocabflow'@'localhost';
   FLUSH PRIVILEGES;

   -- 退出
   EXIT;
   ```

### 4.2 配置后端

1. 进入后端目录：
   ```bash
   cd /Users/yu.sun/Documents/workspace/python-workspace/vocab-card/miniprogram/backend
   ```

2. 创建 Python 虚拟环境（推荐）：
   ```bash
   python3 -m venv venv

   # macOS/Linux 激活
   source venv/bin/activate

   # Windows 激活
   venv\Scripts\activate
   ```

3. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

4. 创建配置文件 `.env`：
   ```bash
   # 在 backend 目录下创建 .env 文件
   touch .env   # macOS/Linux
   # Windows 用记事本创建
   ```

5. 编辑 `.env` 文件，填入以下内容：
   ```env
   # 数据库配置
   DATABASE_URL=mysql+pymysql://vocabflow:your_password_here@localhost:3306/vocabflow

   # 微信小程序配置（从微信公众平台获取）
   WX_APP_ID=你的AppID
   WX_APP_SECRET=你的AppSecret

   # JWT 密钥（随便填一个复杂的字符串）
   SECRET_KEY=your-super-secret-key-change-this-in-production-1234567890

   # 调试模式
   DEBUG=True
   ```

### 4.3 导入词汇数据

创建数据导入脚本 `import_data.py`：

```python
"""
将桌面端词汇数据导入到后端数据库
"""
import json
import sys
sys.path.append('app')

from sqlalchemy.orm import Session
from app.database import engine, Base, SessionLocal
from app.models import Vocabulary

# 创建表
Base.metadata.create_all(bind=engine)

# 读取词汇数据
vocab_file = '../../../data/vocabulary.json'  # 调整路径

with open(vocab_file, 'r', encoding='utf-8') as f:
    vocab_list = json.load(f)

# 导入数据
db = SessionLocal()
count = 0

for item in vocab_list:
    # 检查是否已存在
    existing = db.query(Vocabulary).filter(
        Vocabulary.word == item['word'],
        Vocabulary.meaning == item['meaning']
    ).first()

    if not existing:
        vocab = Vocabulary(
            word=item['word'],
            phonetic=item.get('phonetic', ''),
            meaning=item['meaning'],
            example=item.get('example', ''),
            scene=item.get('scene'),
            week=item.get('week', 1)
        )
        db.add(vocab)
        count += 1

db.commit()
db.close()

print(f'成功导入 {count} 个词汇')
```

运行导入：
```bash
python import_data.py
```

### 4.4 启动后端服务

```bash
# 确保在 backend 目录下，且已激活虚拟环境
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

看到以下输出表示启动成功：
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### 4.5 验证后端

打开浏览器访问：
- http://localhost:8000 - 应显示 API 信息
- http://localhost:8000/docs - Swagger API 文档

---

## 五、配置小程序前端

### 5.1 修改 API 地址

编辑 `frontend/utils/request.ts`：

```typescript
// 开发环境使用本地地址
const BASE_URL = 'http://localhost:8000';

// 正式发布时改为你的服务器地址
// const BASE_URL = 'https://your-domain.com';
```

### 5.2 添加 TabBar 图标

在 `frontend/assets/icons/` 目录下添加以下图标文件（81x81 像素 PNG）：

- `home.png` - 首页图标（灰色）
- `home-active.png` - 首页图标（紫色）
- `learn.png` - 学习图标（灰色）
- `learn-active.png` - 学习图标（紫色）
- `wrong.png` - 错题图标（灰色）
- `wrong-active.png` - 错题图标（紫色）
- `profile.png` - 我的图标（灰色）
- `profile-active.png` - 我的图标（紫色）

> 可以使用 [阿里巴巴矢量图标库](https://www.iconfont.cn/) 下载免费图标

### 5.3 导入到微信开发者工具

1. 打开微信开发者工具

2. 点击 **「+」** 创建新项目

3. 填写项目信息：
   - **项目名称**: VocabFlow
   - **目录**: 选择 `miniprogram/frontend` 文件夹
   - **AppID**: 填入你的小程序 AppID
   - **开发模式**: 小程序
   - **后端服务**: 不使用云服务

4. 点击 **「确定」** 创建项目

---

## 六、本地测试

### 6.1 配置不校验域名

由于本地开发使用 `localhost`，需要关闭域名校验：

1. 在微信开发者工具中，点击右上角 **「详情」**

2. 选择 **「本地设置」** 标签页

3. 勾选 **「不校验合法域名、web-view...」**

### 6.2 启动测试

1. 确保后端服务正在运行（终端显示 Uvicorn running）

2. 在微信开发者工具中点击 **「编译」**

3. 左侧模拟器中应该能看到小程序界面

4. 点击各个功能进行测试

### 6.3 真机测试

1. 在微信开发者工具中点击 **「预览」**

2. 用手机微信扫描二维码

3. 在手机上测试各项功能

> 注意：真机测试时，手机和电脑需要在同一局域网内

---

## 七、正式发布

### 7.1 部署后端到服务器

**推荐使用云服务器（如阿里云、腾讯云）**

1. 购买云服务器（最低配置即可）

2. 安装 Python、MySQL、Nginx

3. 上传后端代码到服务器

4. 配置 Nginx 反向代理：
   ```nginx
   server {
       listen 443 ssl;
       server_name your-domain.com;

       ssl_certificate /path/to/cert.pem;
       ssl_certificate_key /path/to/key.pem;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

5. 使用 systemd 或 supervisor 管理后端进程

### 7.2 配置小程序服务器域名

1. 登录微信公众平台

2. 「开发」→「开发管理」→「开发设置」

3. 在「服务器域名」添加：
   ```
   request合法域名: https://your-domain.com
   ```

### 7.3 修改前端 API 地址

编辑 `frontend/utils/request.ts`：
```typescript
const BASE_URL = 'https://your-domain.com';
```

### 7.4 提交审核

1. 在微信开发者工具中点击 **「上传」**

2. 填写版本号和备注

3. 登录微信公众平台

4. 「管理」→「版本管理」

5. 在「开发版本」中点击 **「提交审核」**

6. 填写审核信息，等待审核通过（通常 1-3 天）

7. 审核通过后，点击 **「发布」**

---

## 八、常见问题

### Q1: 后端启动报错 "ModuleNotFoundError"

**原因**: 依赖未安装完全

**解决**:
```bash
pip install -r requirements.txt
```

### Q2: 数据库连接失败

**原因**: MySQL 配置错误

**检查**:
1. MySQL 服务是否启动
2. 用户名密码是否正确
3. 数据库是否已创建

```bash
# 测试连接
mysql -u vocabflow -p -h localhost vocabflow
```

### Q3: 小程序请求失败 "request:fail"

**原因**:
1. 后端未启动
2. 域名配置错误
3. 未勾选「不校验合法域名」

**解决**:
1. 确认后端正在运行
2. 确认 BASE_URL 配置正确
3. 开发时勾选「不校验合法域名」

### Q4: 微信登录失败

**原因**: AppID 或 AppSecret 配置错误

**解决**:
1. 检查 `.env` 文件中的配置
2. 确认 AppSecret 是最新的（重置后需要更新）

### Q5: 真机预览时请求失败

**原因**: 手机无法访问电脑的 localhost

**解决**:
1. 确保手机和电脑在同一 WiFi 下
2. 将 BASE_URL 改为电脑的局域网 IP：
   ```typescript
   const BASE_URL = 'http://192.168.1.xxx:8000';
   ```
3. 查看电脑 IP：
   - macOS: `ifconfig | grep "inet "`
   - Windows: `ipconfig`

### Q6: 如何查看后端日志

```bash
# 启动时会在终端显示日志
uvicorn app.main:app --reload

# 或查看保存的日志文件
tail -f logs/app.log
```

---

## 联系支持

如果遇到其他问题，可以：

1. 查看后端 API 文档：http://localhost:8000/docs
2. 查看微信小程序官方文档：https://developers.weixin.qq.com/miniprogram/dev/
3. 在项目中提 Issue

---

**祝你部署顺利！** 🎉
