# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

VocabFlow — 基于 SM-2 间隔重复算法的英语词汇学习工具。包含两个平台：

- **桌面应用**（已上线）：PyQt5 GUI，本地 SQLite 存储
- **微信小程序**（开发中）：`miniprogram/` 下的 FastAPI 后端 + 微信小程序前端

## Commands

### 桌面应用

```bash
pip install -r requirements.txt   # 仅 PyQt5>=5.15.0
python main.py                    # 启动桌面应用
```

### 小程序后端

```bash
cd miniprogram/backend
pip install -r requirements.txt
python app/main.py                # FastAPI 服务 http://localhost:8000
```

### 词汇生成工具

```bash
python tools/vocab_generator.py --list-scenes          # 查看现有场景
python tools/vocab_generator.py --scene "场景名" --count 10  # AI 生成词汇
python tools/vocab_generator.py --merge                 # 合并到主词汇库
```

## Architecture

### 桌面应用（根目录）

```
main.py → MainWindow → 5 个页面 Widget（通过 QStackedWidget 切换）
                        ├── DashboardWidget      # 学习统计概览
                        ├── CardWidget           # 卡片翻转与拼写答题
                        ├── ConversationWidget   # 对话训练（填空/角色扮演/翻译）
                        ├── SettingsWidget       # API 密钥与提供商配置
                        └── VocabGeneratorWidget # AI 词汇生成
```

**数据流**：Widget → 业务逻辑（`spaced_repetition.py` / `conversation_modes.py`）→ `Database` 类 → SQLite

**核心模块**：

| 文件 | 职责 |
|------|------|
| `models.py` | dataclass 数据模型（Vocabulary/ReviewLog/Conversation 等） |
| `database.py` | SQLite CRUD，`Database` 类管理所有表操作 |
| `spaced_repetition.py` | SM-2 算法：`calculate_next_review()` 计算间隔与难度因子 |
| `conversation_modes.py` | 对话训练逻辑，编辑距离相似度算法 |
| `config.py` | `ConfigManager` 单例，管理 6 个 LLM 提供商配置 |

### 小程序（miniprogram/）

```
miniprogram/
├── backend/          # FastAPI + SQLAlchemy + JWT 认证
│   └── app/
│       ├── main.py          # FastAPI 入口
│       ├── api/             # 路由：auth / vocabulary / learning
│       ├── models/          # ORM 模型
│       └── services/sm2.py  # 服务端 SM-2 算法
└── frontend/         # 微信小程序（TypeScript + WXML）
    └── pages/        # 4 个 tab 页：index / learn / wrong / profile
```

### 数据

- `data/vocabulary.json` — 118 个核心词汇，12 个生活场景
- `data/conversations.json` — 31 组对话数据
- `data/generated/` — AI 生成的词汇（待合并）
- `config/settings.json` — LLM API 密钥配置（勿提交）
- `vocab_card.db` — SQLite 本地数据库

### SM-2 算法

词汇状态流转：`new → learning → reviewing → mastered`

质量评分：`QUALITY_HARD=1`（重置）、`QUALITY_GOOD=3`（递增间隔）、`QUALITY_EASY=5`（加速间隔）

难度因子公式：`EF' = EF + (0.1 - (5-q) * (0.08 + (5-q) * 0.02))`，下限 1.3

### LLM 提供商

`config.py` 中 `MODEL_PROVIDERS` 支持：Anthropic / OpenAI / DeepSeek / Moonshot / SiliconFlow / 智谱。配置存储在 `config/settings.json`。
