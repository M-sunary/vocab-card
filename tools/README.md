# 词汇扩展工具

本目录包含用于扩展 VocabFlow 词汇库的工具。

## 工具列表

| 工具 | 功能 | 是否需要 API |
|------|------|-------------|
| `vocab_generator.py` | AI 自动生成词汇 | 需要 Claude API |
| `vocab_template.py` | 生成词汇模板 | 不需要 |

---

## 方法一：AI 自动生成（推荐）

### 前置要求

```bash
# 安装依赖
pip install anthropic

# 设置 API 密钥
export ANTHROPIC_API_KEY='your-api-key'
```

### 使用方法

```bash
# 1. 查看现有场景
python tools/vocab_generator.py --list-scenes

# 2. 查看推荐新场景
python tools/vocab_generator.py --suggest

# 3. 生成新场景词汇
python tools/vocab_generator.py --scene "银行与金融" --count 15

# 4. 生成高级难度词汇
python tools/vocab_generator.py --scene "法律与权益" --count 10 --difficulty advanced

# 5. 合并到主词汇库
python tools/vocab_generator.py --merge
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--scene, -s` | 场景名称 | 必填 |
| `--count, -c` | 词汇数量 | 10 |
| `--week, -w` | 学习周次 | 自动递增 |
| `--difficulty, -d` | 难度 (beginner/intermediate/advanced) | intermediate |
| `--list-scenes` | 列出现有场景 | - |
| `--suggest` | 推荐新场景 | - |
| `--merge` | 合并生成的词汇 | - |
| `--no-preview` | 不预览结果 | - |
| `--auto-save` | 自动保存 | - |

---

## 方法二：模板 + AI 辅助

适合没有 API 密钥的用户，或想要更精细控制生成内容的场景。

### 步骤 1：生成 AI 提示词

```bash
# 生成提示词（复制到 Claude/ChatGPT）
python tools/vocab_template.py --scene "银行与金融" --generate-prompt

# 或者从单词列表生成
python tools/vocab_template.py --scene "银行与金融" --from-words words.txt --generate-prompt
```

### 步骤 2：使用 AI 生成

将生成的提示词复制到 [Claude](https://claude.ai) 或 ChatGPT，获取 JSON 格式的词汇数据。

### 步骤 3：保存并合并

1. 将 AI 返回的 JSON 保存到 `data/generated/` 目录
2. 运行 `python tools/vocab_generator.py --merge` 合并

---

## 方法三：手动添加

直接编辑 `data/vocabulary.json` 文件，按照以下格式添加：

```json
{
  "word": "account",
  "phonetic": "/əˈkaʊnt/",
  "meaning": "账户",
  "example": "I'd like to open an account.",
  "scene": "银行与金融",
  "week": 13
}
```

---

## 推荐扩展场景

| 场景 | 描述 | 难度 |
|------|------|------|
| 银行与金融 | 开户、转账、贷款、投资 | 中级 |
| 健身与运动 | 健身房、跑步、游泳、瑜伽 | 初级 |
| 美容美发 | 理发、美甲、护肤 | 初级 |
| 租房与房产 | 租房、签约、装修 | 中级 |
| 汽车与驾驶 | 加油、修车、考驾照 | 中级 |
| 快递与物流 | 寄件、取件、海关 | 初级 |
| 网络与科技 | 上网、软件、智能设备 | 中级 |
| 教育与学习 | 报名、考试、培训 | 中级 |
| 法律与权益 | 合同、维权、报警 | 高级 |
| 宠物与养护 | 养狗、看兽医、寄养 | 初级 |

---

## 数据文件结构

```
data/
├── vocabulary.json      # 主词汇库（118个词汇）
├── conversations.json   # 对话数据（31组）
├── generated/           # AI 生成的词汇（待合并）
│   └── 银行与金融_20240125_123456.json
└── templates/           # 词汇模板
    └── 银行与金融_template.json
```

---

## 常见问题

### Q: 生成的词汇质量如何保证？

A:
1. 生成后会显示预览，可以检查后再保存
2. 合并时会自动跳过重复词汇
3. 建议对生成的词汇进行人工审核

### Q: 可以生成多少词汇？

A: 理论上没有限制，但建议：
- 每次生成 10-20 个
- 保持每个场景 10-15 个核心词汇
- 避免过度扩展导致学习负担

### Q: 生成的对话数据呢？

A: 对话数据需要单独生成，格式参考 `data/conversations.json`。后续会添加对话生成工具。

---

## 示例：扩展"银行与金融"场景

```bash
# 1. 生成词汇
python tools/vocab_generator.py --scene "银行与金融" --count 12 --week 13

# 2. 预览并确认保存

# 3. 合并到主词汇库
python tools/vocab_generator.py --merge

# 4. 重启应用，新词汇将出现在学习列表中
```
