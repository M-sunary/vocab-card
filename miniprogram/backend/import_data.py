"""
将桌面端词汇数据导入到后端数据库

使用方法:
    python import_data.py
"""
import json
import os
import sys

# 添加 app 目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import engine, Base, SessionLocal
from app.models import Vocabulary


def import_vocabulary(vocab_file: str):
    """导入词汇数据"""
    # 创建表
    Base.metadata.create_all(bind=engine)

    # 检查文件是否存在
    if not os.path.exists(vocab_file):
        print(f"错误: 找不到词汇文件 {vocab_file}")
        return

    # 读取词汇数据
    with open(vocab_file, 'r', encoding='utf-8') as f:
        vocab_list = json.load(f)

    print(f"读取到 {len(vocab_list)} 个词汇")

    # 导入数据
    db = SessionLocal()
    imported = 0
    skipped = 0

    try:
        for item in vocab_list:
            # 检查是否已存在
            existing = db.query(Vocabulary).filter(
                Vocabulary.word == item['word'],
                Vocabulary.meaning == item['meaning']
            ).first()

            if existing:
                skipped += 1
                continue

            vocab = Vocabulary(
                word=item['word'],
                phonetic=item.get('phonetic', ''),
                meaning=item['meaning'],
                example=item.get('example', ''),
                scene=item.get('scene'),
                week=item.get('week', 1)
            )
            db.add(vocab)
            imported += 1

        db.commit()
        print(f"\n导入完成!")
        print(f"  - 成功导入: {imported} 个")
        print(f"  - 跳过重复: {skipped} 个")

    except Exception as e:
        db.rollback()
        print(f"导入失败: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    # 默认词汇文件路径
    default_path = "../../data/vocabulary.json"

    # 支持命令行参数指定路径
    vocab_file = sys.argv[1] if len(sys.argv) > 1 else default_path

    print("=" * 50)
    print("VocabFlow 词汇数据导入工具")
    print("=" * 50)
    print(f"\n词汇文件: {vocab_file}")

    import_vocabulary(vocab_file)
