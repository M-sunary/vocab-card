#!/usr/bin/env python3
"""
词汇模板生成器（离线版）

为用户生成词汇模板，用户可以手动填写或使用 AI 工具辅助填写。
不需要 API 密钥即可使用。

使用方法:
    python vocab_template.py --scene "银行业务" --count 10
    python vocab_template.py --from-words words.txt --scene "银行业务"
"""

import json
import argparse
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
VOCAB_FILE = PROJECT_ROOT / "data" / "vocabulary.json"
TEMPLATE_DIR = PROJECT_ROOT / "data" / "templates"


def get_next_week_number() -> int:
    """获取下一个周次编号"""
    if VOCAB_FILE.exists():
        with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
            vocab = json.load(f)
        return max([item.get('week', 0) for item in vocab], default=0) + 1
    return 13  # 现有12周


def create_empty_template(scene: str, count: int, week: int) -> list:
    """创建空白词汇模板"""
    template = []
    for i in range(count):
        template.append({
            "word": f"[词汇{i+1}]",
            "phonetic": "/音标/",
            "meaning": "[中文含义]",
            "example": "[例句]",
            "scene": scene,
            "week": week
        })
    return template


def create_template_from_words(words: list, scene: str, week: int) -> list:
    """从单词列表创建模板"""
    template = []
    for word in words:
        word = word.strip()
        if word:
            template.append({
                "word": word,
                "phonetic": "/待填写/",
                "meaning": "[待填写中文含义]",
                "example": f"[使用 {word} 的例句]",
                "scene": scene,
                "week": week
            })
    return template


def generate_prompt_for_ai(scene: str, words: list = None) -> str:
    """生成可以复制给 AI 的提示词"""
    if words:
        word_list = ", ".join(words)
        prompt = f"""请为以下英语单词/短语提供学习信息，场景是「{scene}」：

单词列表: {word_list}

请按以下 JSON 格式返回（可直接复制使用）:
```json
[
  {{
    "word": "单词",
    "phonetic": "/美式音标/",
    "meaning": "中文含义",
    "example": "简短例句",
    "scene": "{scene}",
    "week": 13
  }}
]
```

要求:
1. 音标使用美式发音 IPA 格式
2. 例句简短实用
3. 确保 JSON 格式正确"""
    else:
        prompt = f"""请为「{scene}」场景生成 10 个实用英语词汇/短语。

请按以下 JSON 格式返回（可直接复制使用）:
```json
[
  {{
    "word": "单词或短语",
    "phonetic": "/美式音标/",
    "meaning": "中文含义",
    "example": "简短例句",
    "scene": "{scene}",
    "week": 13
  }}
]
```

要求:
1. 选择该场景中最常用的词汇
2. 难度适中（B1-B2级别）
3. 音标使用美式发音 IPA
4. 例句简短实用"""

    return prompt


def save_template(template: list, scene: str, suffix: str = "") -> str:
    """保存模板文件"""
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_scene = scene.replace(" ", "_").replace("/", "_")
    filename = f"{safe_scene}_{timestamp}{suffix}.json"
    filepath = TEMPLATE_DIR / filename

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(template, f, ensure_ascii=False, indent=2)

    return str(filepath)


def main():
    parser = argparse.ArgumentParser(description="词汇模板生成器（离线版）")

    parser.add_argument('--scene', '-s', type=str, required=True, help='场景名称')
    parser.add_argument('--count', '-c', type=int, default=10, help='词汇数量（默认10）')
    parser.add_argument('--week', '-w', type=int, help='学习周次')
    parser.add_argument('--from-words', '-f', type=str, help='从单词文件读取（每行一个单词）')
    parser.add_argument('--generate-prompt', '-g', action='store_true', help='生成 AI 提示词')

    args = parser.parse_args()

    week = args.week if args.week else get_next_week_number()

    # 从文件读取单词
    words = []
    if args.from_words:
        with open(args.from_words, 'r', encoding='utf-8') as f:
            words = [line.strip() for line in f if line.strip()]
        print(f"从文件读取了 {len(words)} 个单词")

    # 生成 AI 提示词
    if args.generate_prompt:
        prompt = generate_prompt_for_ai(args.scene, words if words else None)
        print("\n" + "="*60)
        print("复制以下提示词到 Claude/ChatGPT:")
        print("="*60)
        print(prompt)
        print("="*60)

        # 保存提示词
        prompt_file = TEMPLATE_DIR / f"{args.scene}_prompt.txt"
        TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
        with open(prompt_file, 'w', encoding='utf-8') as f:
            f.write(prompt)
        print(f"\n提示词已保存到: {prompt_file}")
        return

    # 生成模板
    if words:
        template = create_template_from_words(words, args.scene, week)
    else:
        template = create_empty_template(args.scene, args.count, week)

    # 保存模板
    filepath = save_template(template, args.scene, "_template")
    print(f"\n模板已保存到: {filepath}")
    print(f"请编辑文件填写词汇信息，然后使用 vocab_generator.py --merge 合并到主词汇库")


if __name__ == "__main__":
    main()
