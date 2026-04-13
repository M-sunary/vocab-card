# VocabCard - 英语词汇学习工具

基于 SM-2 间隔重复算法的英语词汇学习应用。

## 功能

- 词汇学习与复习
- SM-2 间隔重复算法
- AI 辅助生成词汇
- 桌面应用 + 微信小程序

## 运行

### 桌面应用

```bash
pip install -r requirements.txt
python main.py
```

### 小程序后端

```bash
cd miniprogram/backend
pip install -r requirements.txt
python app/main.py
```

## 依赖

- PyQt5 (桌面)
- FastAPI (后端)
- SQLite

## 项目结构

```
主目录/         # 桌面应用
miniprogram/
  backend/    # FastAPI 后端
  frontend/   # 微信小程序
```