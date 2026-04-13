#!/usr/bin/env python3
"""
AI 辅助词汇生成工具

使用 Claude API 根据场景自动生成高质量词汇数据
支持生成：单词、音标、含义、例句

使用方法:
    python vocab_generator.py --scene "银行业务" --count 10
    python vocab_generator.py --scene "健身运动" --week 13 --count 15
    python vocab_generator.py --list-scenes  # 查看现有场景
    python vocab_generator.py --merge  # 合并生成的词汇到主文件

环境变量:
    ANTHROPIC_API_KEY: Claude API 密钥
"""

import os
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 主词汇文件路径
VOCAB_FILE = PROJECT_ROOT / "data" / "vocabulary.json"
GENERATED_DIR = PROJECT_ROOT / "data" / "generated"


def load_existing_vocabulary() -> list:
    """加载现有词汇"""
    if VOCAB_FILE.exists():
        with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def get_existing_scenes() -> dict:
    """获取现有场景及其词汇数量"""
    vocab = load_existing_vocabulary()
    scenes = {}
    for item in vocab:
        scene = item.get('scene', '未分类')
        scenes[scene] = scenes.get(scene, 0) + 1
    return scenes


def get_next_week_number() -> int:
    """获取下一个周次编号"""
    vocab = load_existing_vocabulary()
    max_week = max([item.get('week', 0) for item in vocab], default=0)
    return max_week + 1


def generate_vocabulary_with_claude(scene: str, count: int, week: int, difficulty: str = "intermediate") -> list:
    """
    使用 Claude API 生成词汇

    Args:
        scene: 场景名称（如"银行业务"）
        count: 生成词汇数量
        week: 学习周次
        difficulty: 难度级别 (beginner/intermediate/advanced)

    Returns:
        生成的词汇列表
    """
    try:
        import anthropic
    except ImportError:
        print("错误: 请先安装 anthropic 库")
        print("运行: pip install anthropic")
        sys.exit(1)

    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        print("错误: 请设置环境变量 ANTHROPIC_API_KEY")
        print("运行: export ANTHROPIC_API_KEY='your-api-key'")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    difficulty_desc = {
        "beginner": "A1-A2级别，日常基础词汇",
        "intermediate": "B1-B2级别，实用场景词汇",
        "advanced": "C1级别，专业深度词汇"
    }

    prompt = f"""请为英语学习者生成 {count} 个与「{scene}」场景相关的实用英语词汇/短语。

要求:
1. 难度级别: {difficulty_desc.get(difficulty, difficulty_desc['intermediate'])}
2. 选择在该场景中真正常用的词汇和短语
3. 包含单词和常用短语/表达
4. 音标使用美式发音 IPA 格式
5. 例句要简短实用，体现真实场景用法
6. 中文含义要准确简洁

请严格按照以下 JSON 数组格式返回，不要添加任何其他内容:
[
  {{
    "word": "英文单词或短语",
    "phonetic": "/美式音标/",
    "meaning": "中文含义",
    "example": "一个简短的例句",
    "scene": "{scene}",
    "week": {week}
  }}
]

注意:
- 只返回 JSON 数组，不要有其他文字
- 确保 JSON 格式正确，可以被直接解析
- 音标要准确，使用标准 IPA 符号
- 避免生成过于简单或过于专业的词汇"""

    print(f"正在生成 {scene} 场景的 {count} 个词汇...")

    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text.strip()

        # 尝试解析 JSON
        # 有时候 Claude 会在 JSON 前后添加 markdown 代码块标记
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            # 移除第一行（```json）和最后一行（```）
            response_text = "\n".join(lines[1:-1])

        vocabulary = json.loads(response_text)

        # 验证数据格式
        required_fields = ['word', 'phonetic', 'meaning', 'example', 'scene', 'week']
        for item in vocabulary:
            for field in required_fields:
                if field not in item:
                    print(f"警告: 词汇 '{item.get('word', 'unknown')}' 缺少字段 '{field}'")

        print(f"成功生成 {len(vocabulary)} 个词汇")
        return vocabulary

    except json.JSONDecodeError as e:
        print(f"JSON 解析错误: {e}")
        print(f"原始响应:\n{response_text[:500]}...")
        return []
    except Exception as e:
        print(f"API 调用错误: {e}")
        return []


def save_generated_vocabulary(vocabulary: list, scene: str) -> str:
    """保存生成的词汇到临时文件"""
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_scene = scene.replace(" ", "_").replace("/", "_")
    filename = f"{safe_scene}_{timestamp}.json"
    filepath = GENERATED_DIR / filename

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(vocabulary, f, ensure_ascii=False, indent=2)

    print(f"词汇已保存到: {filepath}")
    return str(filepath)


def sync_to_database():
    """同步词汇到数据库"""
    try:
        # 导入数据库模块
        sys.path.insert(0, str(PROJECT_ROOT))
        from database import Database

        db = Database()
        count = db.import_from_json(str(VOCAB_FILE))
        print(f"同步到数据库: 新增 {count} 个词汇")
        return count
    except Exception as e:
        print(f"同步数据库失败: {e}")
        return 0


def merge_vocabulary_files():
    """合并所有生成的词汇到主词汇文件"""
    if not GENERATED_DIR.exists():
        print("没有找到生成的词汇文件")
        return

    generated_files = list(GENERATED_DIR.glob("*.json"))
    if not generated_files:
        print("没有找到生成的词汇文件")
        return

    print(f"找到 {len(generated_files)} 个待合并文件:")
    for f in generated_files:
        print(f"  - {f.name}")

    # 加载现有词汇
    existing_vocab = load_existing_vocabulary()
    existing_words = {item['word'].lower() for item in existing_vocab}

    # 合并新词汇
    new_count = 0
    duplicate_count = 0

    for filepath in generated_files:
        with open(filepath, 'r', encoding='utf-8') as f:
            new_vocab = json.load(f)

        for item in new_vocab:
            word_lower = item['word'].lower()
            if word_lower not in existing_words:
                existing_vocab.append(item)
                existing_words.add(word_lower)
                new_count += 1
            else:
                duplicate_count += 1
                print(f"  跳过重复词汇: {item['word']}")

    # 保存合并后的词汇
    with open(VOCAB_FILE, 'w', encoding='utf-8') as f:
        json.dump(existing_vocab, f, ensure_ascii=False, indent=2)

    print(f"\n合并完成:")
    print(f"  - 新增 JSON: {new_count}")
    print(f"  - 跳过重复: {duplicate_count}")
    print(f"  - JSON 总词汇: {len(existing_vocab)}")

    # 同步到数据库
    print("\n同步到数据库...")
    sync_to_database()

    # 询问是否删除已合并的文件
    response = input("\n是否删除已合并的生成文件? (y/n): ")
    if response.lower() == 'y':
        for filepath in generated_files:
            filepath.unlink()
        print("已删除生成文件")


def preview_vocabulary(vocabulary: list):
    """预览生成的词汇"""
    print("\n" + "="*60)
    print("生成的词汇预览:")
    print("="*60)

    for i, item in enumerate(vocabulary, 1):
        print(f"\n{i}. {item['word']}")
        print(f"   音标: {item['phonetic']}")
        print(f"   含义: {item['meaning']}")
        print(f"   例句: {item['example']}")

    print("\n" + "="*60)


def suggest_new_scenes() -> list:
    """推荐可以扩展的新场景"""
    suggestions = [
        ("银行与金融", "开户、转账、贷款、投资等"),
        ("健身与运动", "健身房、跑步、游泳、瑜伽等"),
        ("美容美发", "理发、美甲、护肤等"),
        ("租房与房产", "租房、签约、装修等"),
        ("汽车与驾驶", "加油、修车、考驾照等"),
        ("快递与物流", "寄件、取件、海关等"),
        ("网络与科技", "上网、软件、智能设备等"),
        ("教育与学习", "报名、考试、培训等"),
        ("法律与权益", "合同、维权、报警等"),
        ("宠物与养护", "养狗、看兽医、寄养等"),
    ]
    return suggestions


def generate_demo_vocabulary() -> list:
    """生成演示用的示例词汇（无需API）"""
    return [
        {
            "word": "account",
            "phonetic": "/əˈkaʊnt/",
            "meaning": "账户",
            "example": "I'd like to open a savings account.",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "transfer",
            "phonetic": "/trænsˈfɜːr/",
            "meaning": "转账",
            "example": "Can I transfer money to another bank?",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "withdraw",
            "phonetic": "/wɪðˈdrɔː/",
            "meaning": "取款",
            "example": "I need to withdraw some cash.",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "deposit",
            "phonetic": "/dɪˈpɒzɪt/",
            "meaning": "存款",
            "example": "I want to deposit this check.",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "balance",
            "phonetic": "/ˈbæləns/",
            "meaning": "余额",
            "example": "What's my current balance?",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "loan",
            "phonetic": "/loʊn/",
            "meaning": "贷款",
            "example": "I'm applying for a home loan.",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "interest rate",
            "phonetic": "/ˈɪntrəst reɪt/",
            "meaning": "利率",
            "example": "What's the interest rate on this account?",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "ATM",
            "phonetic": "/ˌeɪ tiː ˈem/",
            "meaning": "自动取款机",
            "example": "Is there an ATM nearby?",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "PIN",
            "phonetic": "/pɪn/",
            "meaning": "密码/PIN码",
            "example": "Please enter your PIN.",
            "scene": "银行与金融",
            "week": 13
        },
        {
            "word": "statement",
            "phonetic": "/ˈsteɪtmənt/",
            "meaning": "账单/对账单",
            "example": "Can I get a bank statement?",
            "scene": "银行与金融",
            "week": 13
        }
    ]


def main():
    parser = argparse.ArgumentParser(
        description="AI 辅助词汇生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python vocab_generator.py --scene "银行业务" --count 10
  python vocab_generator.py --scene "健身运动" --week 13 --count 15 --difficulty advanced
  python vocab_generator.py --list-scenes
  python vocab_generator.py --suggest
  python vocab_generator.py --merge
        """
    )

    parser.add_argument('--scene', '-s', type=str, help='场景名称（如"银行业务"）')
    parser.add_argument('--count', '-c', type=int, default=10, help='生成词汇数量（默认10）')
    parser.add_argument('--week', '-w', type=int, help='学习周次（默认自动递增）')
    parser.add_argument('--difficulty', '-d', choices=['beginner', 'intermediate', 'advanced'],
                        default='intermediate', help='难度级别（默认intermediate）')
    parser.add_argument('--list-scenes', action='store_true', help='列出现有场景')
    parser.add_argument('--suggest', action='store_true', help='推荐新场景')
    parser.add_argument('--merge', action='store_true', help='合并生成的词汇到主文件')
    parser.add_argument('--sync', action='store_true', help='仅同步 JSON 到数据库')
    parser.add_argument('--no-preview', action='store_true', help='不预览生成结果')
    parser.add_argument('--auto-save', action='store_true', help='自动保存，不询问')
    parser.add_argument('--demo', action='store_true', help='演示模式（使用示例数据，无需API）')

    args = parser.parse_args()

    # 列出现有场景
    if args.list_scenes:
        scenes = get_existing_scenes()
        print("\n现有场景及词汇数量:")
        print("-" * 40)
        for scene, count in sorted(scenes.items()):
            print(f"  {scene}: {count} 个词汇")
        print(f"\n总计: {sum(scenes.values())} 个词汇")
        return

    # 推荐新场景
    if args.suggest:
        print("\n推荐扩展的新场景:")
        print("-" * 50)
        for scene, desc in suggest_new_scenes():
            print(f"  {scene}")
            print(f"    描述: {desc}")
        print("\n使用示例:")
        print('  python vocab_generator.py --scene "银行与金融" --count 15')
        return

    # 仅同步数据库
    if args.sync:
        sync_to_database()
        return

    # 合并词汇
    if args.merge:
        merge_vocabulary_files()
        return

    # 演示模式
    if args.demo:
        demo_vocabulary = generate_demo_vocabulary()
        preview_vocabulary(demo_vocabulary)
        print("\n这是演示数据。要生成真实词汇，请设置 ANTHROPIC_API_KEY 环境变量。")
        return

    # 生成词汇
    if args.scene:
        week = args.week if args.week else get_next_week_number()

        vocabulary = generate_vocabulary_with_claude(
            scene=args.scene,
            count=args.count,
            week=week,
            difficulty=args.difficulty
        )

        if not vocabulary:
            print("生成失败，请检查 API 配置")
            return

        # 预览
        if not args.no_preview:
            preview_vocabulary(vocabulary)

        # 保存
        if args.auto_save:
            save_generated_vocabulary(vocabulary, args.scene)
        else:
            response = input("\n是否保存生成的词汇? (y/n): ")
            if response.lower() == 'y':
                save_generated_vocabulary(vocabulary, args.scene)
            else:
                print("已取消保存")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
