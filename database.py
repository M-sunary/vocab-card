"""
数据库管理模块
"""
import sqlite3
import json
import os
from datetime import date, datetime
from typing import List, Optional
from contextlib import contextmanager

from models import Vocabulary, ReviewLog, Conversation, ConversationLine, ConversationProgress


class Database:
    """SQLite数据库管理类"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            # 默认在项目目录下创建数据库
            base_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(base_dir, 'vocab_card.db')
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 创建词汇表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS vocabulary (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word TEXT NOT NULL,
                    phonetic TEXT,
                    meaning TEXT NOT NULL,
                    example TEXT,
                    scene TEXT,
                    week INTEGER,
                    status TEXT DEFAULT 'new',
                    ease_factor REAL DEFAULT 2.5,
                    interval INTEGER DEFAULT 0,
                    repetitions INTEGER DEFAULT 0,
                    next_review TEXT,
                    last_review TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
            ''')

            # 创建复习记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS review_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vocab_id INTEGER,
                    quality INTEGER,
                    reviewed_at TEXT,
                    FOREIGN KEY (vocab_id) REFERENCES vocabulary(id)
                )
            ''')

            # 创建对话表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene TEXT NOT NULL,
                    title TEXT NOT NULL,
                    difficulty INTEGER DEFAULT 1,
                    created_at TEXT
                )
            ''')

            # 创建对话内容表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS conversation_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    line_order INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    english TEXT NOT NULL,
                    chinese TEXT NOT NULL,
                    key_words TEXT,
                    blank_positions TEXT,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                )
            ''')

            # 创建对话训练进度表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS conversation_progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    score INTEGER DEFAULT 0,
                    attempts INTEGER DEFAULT 0,
                    completed_at TEXT,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                )
            ''')

            # 创建错题集表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS wrong_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vocab_id INTEGER NOT NULL,
                    wrong_count INTEGER DEFAULT 1,
                    last_wrong_at TEXT,
                    is_resolved INTEGER DEFAULT 0,
                    FOREIGN KEY (vocab_id) REFERENCES vocabulary(id),
                    UNIQUE(vocab_id)
                )
            ''')

            conn.commit()

    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    # ==================== 词汇操作 ====================

    def add_vocabulary(self, vocab: Vocabulary) -> int:
        """添加词汇，返回ID"""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO vocabulary
                (word, phonetic, meaning, example, scene, week, status,
                 ease_factor, interval, repetitions, next_review, last_review,
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                vocab.word, vocab.phonetic, vocab.meaning, vocab.example,
                vocab.scene, vocab.week, vocab.status, vocab.ease_factor,
                vocab.interval, vocab.repetitions,
                vocab.next_review.isoformat() if vocab.next_review else None,
                vocab.last_review.isoformat() if vocab.last_review else None,
                now, now
            ))
            conn.commit()
            return cursor.lastrowid

    def get_vocabulary_by_id(self, vocab_id: int) -> Optional[Vocabulary]:
        """根据ID获取词汇"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM vocabulary WHERE id = ?', (vocab_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_vocabulary(row)
            return None

    def get_all_vocabulary(self) -> List[Vocabulary]:
        """获取所有词汇"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM vocabulary ORDER BY week, id')
            rows = cursor.fetchall()
            return [self._row_to_vocabulary(row) for row in rows]

    def get_due_vocabulary(self, limit: int = 20, scene: str = None) -> List[Vocabulary]:
        """获取今天需要复习的词汇，可按场景筛选"""
        today = date.today().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # 获取新词和需要复习的词
            if scene and scene != "全部场景":
                cursor.execute('''
                    SELECT * FROM vocabulary
                    WHERE scene = ? AND (
                        status = 'new'
                        OR next_review IS NULL
                        OR next_review <= ?
                    )
                    ORDER BY
                        CASE WHEN status = 'new' THEN 0 ELSE 1 END,
                        next_review ASC
                    LIMIT ?
                ''', (scene, today, limit))
            else:
                cursor.execute('''
                    SELECT * FROM vocabulary
                    WHERE status = 'new'
                       OR next_review IS NULL
                       OR next_review <= ?
                    ORDER BY
                        CASE WHEN status = 'new' THEN 0 ELSE 1 END,
                        next_review ASC
                    LIMIT ?
                ''', (today, limit))
            rows = cursor.fetchall()
            return [self._row_to_vocabulary(row) for row in rows]

    def get_all_scenes(self) -> List[str]:
        """获取所有场景列表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT scene FROM vocabulary
                WHERE scene IS NOT NULL
                ORDER BY week
            ''')
            return [row['scene'] for row in cursor.fetchall()]

    def get_scenes_with_due_count(self) -> List[dict]:
        """获取所有场景及其待复习词汇数"""
        today = date.today().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT scene, COUNT(*) as count
                FROM vocabulary
                WHERE scene IS NOT NULL
                  AND (status = 'new' OR next_review IS NULL OR next_review <= ?)
                GROUP BY scene
                HAVING count > 0
                ORDER BY count DESC
            ''', (today,))
            return [{'scene': row['scene'], 'count': row['count']} for row in cursor.fetchall()]

    def update_vocabulary(self, vocab: Vocabulary):
        """更新词汇"""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE vocabulary SET
                    word = ?, phonetic = ?, meaning = ?, example = ?,
                    scene = ?, week = ?, status = ?, ease_factor = ?,
                    interval = ?, repetitions = ?, next_review = ?,
                    last_review = ?, updated_at = ?
                WHERE id = ?
            ''', (
                vocab.word, vocab.phonetic, vocab.meaning, vocab.example,
                vocab.scene, vocab.week, vocab.status, vocab.ease_factor,
                vocab.interval, vocab.repetitions,
                vocab.next_review.isoformat() if vocab.next_review else None,
                vocab.last_review.isoformat() if vocab.last_review else None,
                now, vocab.id
            ))
            conn.commit()

    def get_vocabulary_count(self) -> int:
        """获取词汇总数"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM vocabulary')
            return cursor.fetchone()[0]

    def get_statistics(self) -> dict:
        """获取学习统计"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 各状态数量
            cursor.execute('''
                SELECT status, COUNT(*) as count
                FROM vocabulary
                GROUP BY status
            ''')
            status_counts = {row['status']: row['count'] for row in cursor.fetchall()}

            # 今日复习数量
            today = date.today().isoformat()
            cursor.execute('''
                SELECT COUNT(*) FROM vocabulary
                WHERE next_review IS NOT NULL AND next_review <= ?
            ''', (today,))
            due_count = cursor.fetchone()[0]

            # 今日已复习数量
            cursor.execute('''
                SELECT COUNT(DISTINCT vocab_id) FROM review_log
                WHERE date(reviewed_at) = ?
            ''', (today,))
            reviewed_today = cursor.fetchone()[0]

            return {
                'total': sum(status_counts.values()),
                'new': status_counts.get('new', 0),
                'learning': status_counts.get('learning', 0),
                'reviewing': status_counts.get('reviewing', 0),
                'mastered': status_counts.get('mastered', 0),
                'due_today': due_count,
                'reviewed_today': reviewed_today
            }

    def _row_to_vocabulary(self, row) -> Vocabulary:
        """将数据库行转换为Vocabulary对象"""
        return Vocabulary.from_dict({
            'id': row['id'],
            'word': row['word'],
            'phonetic': row['phonetic'],
            'meaning': row['meaning'],
            'example': row['example'],
            'scene': row['scene'],
            'week': row['week'],
            'status': row['status'],
            'ease_factor': row['ease_factor'],
            'interval': row['interval'],
            'repetitions': row['repetitions'],
            'next_review': row['next_review'],
            'last_review': row['last_review']
        })

    # ==================== 复习记录操作 ====================

    def add_review_log(self, log: ReviewLog) -> int:
        """添加复习记录"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO review_log (vocab_id, quality, reviewed_at)
                VALUES (?, ?, ?)
            ''', (log.vocab_id, log.quality, log.reviewed_at.isoformat()))
            conn.commit()
            return cursor.lastrowid

    # ==================== 数据导入 ====================

    def import_from_json(self, json_path: str) -> int:
        """从JSON文件导入词汇，返回导入数量"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        count = 0
        for item in data:
            vocab = Vocabulary.from_dict(item)
            # 检查是否已存在
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT id FROM vocabulary WHERE word = ? AND meaning = ?',
                    (vocab.word, vocab.meaning)
                )
                if cursor.fetchone() is None:
                    self.add_vocabulary(vocab)
                    count += 1

        return count

    def clear_all(self):
        """清空所有数据（用于测试）"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM review_log')
            cursor.execute('DELETE FROM vocabulary')
            cursor.execute('DELETE FROM conversation_progress')
            cursor.execute('DELETE FROM conversation_lines')
            cursor.execute('DELETE FROM conversations')
            conn.commit()

    # ==================== 对话操作 ====================

    def get_conversations_by_scene(self, scene: str) -> List[Conversation]:
        """获取场景下的对话列表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if scene == "全部场景":
                cursor.execute('SELECT * FROM conversations ORDER BY difficulty')
            else:
                cursor.execute('SELECT * FROM conversations WHERE scene = ? ORDER BY difficulty', (scene,))

            conversations = []
            for row in cursor.fetchall():
                conv = self._row_to_conversation(row)
                # 加载对话内容
                cursor.execute(
                    'SELECT * FROM conversation_lines WHERE conversation_id = ? ORDER BY line_order',
                    (conv.id,)
                )
                conv.lines = [self._row_to_conversation_line(r) for r in cursor.fetchall()]
                conversations.append(conv)

            return conversations

    def get_conversation_by_id(self, conv_id: int) -> Optional[Conversation]:
        """根据ID获取对话"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM conversations WHERE id = ?', (conv_id,))
            row = cursor.fetchone()
            if row:
                conv = self._row_to_conversation(row)
                cursor.execute(
                    'SELECT * FROM conversation_lines WHERE conversation_id = ? ORDER BY line_order',
                    (conv.id,)
                )
                conv.lines = [self._row_to_conversation_line(r) for r in cursor.fetchall()]
                return conv
            return None

    def get_scene_conversation_status(self, scene: str) -> dict:
        """获取场景对话训练状态"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, cp.score, cp.completed_at
                FROM conversations c
                LEFT JOIN conversation_progress cp ON c.id = cp.conversation_id
                WHERE c.scene = ?
            ''', (scene,))

            total = 0
            completed = 0
            for row in cursor.fetchall():
                total += 1
                if row['completed_at']:
                    completed += 1

            return {'total': total, 'completed': completed}

    def save_conversation_progress(self, conv_id: int, mode: str, score: int):
        """保存对话训练进度"""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # 检查是否已有记录
            cursor.execute(
                'SELECT id, attempts FROM conversation_progress WHERE conversation_id = ?',
                (conv_id,)
            )
            existing = cursor.fetchone()

            if existing:
                cursor.execute('''
                    UPDATE conversation_progress
                    SET mode = ?, score = ?, attempts = ?, completed_at = ?
                    WHERE conversation_id = ?
                ''', (mode, score, existing['attempts'] + 1, now, conv_id))
            else:
                cursor.execute('''
                    INSERT INTO conversation_progress
                    (conversation_id, mode, score, attempts, completed_at)
                    VALUES (?, ?, ?, 1, ?)
                ''', (conv_id, mode, score, now))
            conn.commit()

    def get_conversation_avg_score(self, scene: str) -> float:
        """获取场景对话训练平均分"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT AVG(cp.score) as avg_score
                FROM conversation_progress cp
                JOIN conversations c ON cp.conversation_id = c.id
                WHERE c.scene = ? AND cp.completed_at IS NOT NULL
            ''', (scene,))
            row = cursor.fetchone()
            return row['avg_score'] if row and row['avg_score'] else 0.0

    def get_conversation_count(self) -> int:
        """获取对话总数"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM conversations')
            return cursor.fetchone()[0]

    def import_conversations_from_json(self, json_path: str) -> int:
        """从JSON导入对话数据"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        count = 0
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for conv_data in data:
                # 检查是否已存在
                cursor.execute(
                    'SELECT id FROM conversations WHERE scene = ? AND title = ?',
                    (conv_data['scene'], conv_data['title'])
                )
                if cursor.fetchone():
                    continue

                # 插入对话
                cursor.execute('''
                    INSERT INTO conversations (scene, title, difficulty, created_at)
                    VALUES (?, ?, ?, ?)
                ''', (
                    conv_data['scene'],
                    conv_data['title'],
                    conv_data.get('difficulty', 1),
                    datetime.now().isoformat()
                ))
                conv_id = cursor.lastrowid

                # 插入对话内容
                for i, line in enumerate(conv_data.get('lines', [])):
                    cursor.execute('''
                        INSERT INTO conversation_lines
                        (conversation_id, line_order, role, english, chinese, key_words, blank_positions)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        conv_id, i,
                        line['role'],
                        line['english'],
                        line['chinese'],
                        json.dumps(line.get('key_words', [])),
                        json.dumps(line.get('blank_positions', []))
                    ))
                count += 1
            conn.commit()

        return count

    def _row_to_conversation(self, row) -> Conversation:
        """将数据库行转换为Conversation对象"""
        return Conversation(
            id=row['id'],
            scene=row['scene'],
            title=row['title'],
            difficulty=row['difficulty'],
            lines=[]
        )

    def _row_to_conversation_line(self, row) -> ConversationLine:
        """将数据库行转换为ConversationLine对象"""
        key_words = row['key_words']
        blank_positions = row['blank_positions']

        # 解析JSON字段
        if isinstance(key_words, str):
            key_words = json.loads(key_words) if key_words else []
        if isinstance(blank_positions, str):
            blank_positions = json.loads(blank_positions) if blank_positions else []

        return ConversationLine(
            id=row['id'],
            conversation_id=row['conversation_id'],
            line_order=row['line_order'],
            role=row['role'],
            english=row['english'],
            chinese=row['chinese'],
            key_words=key_words or [],
            blank_positions=blank_positions or []
        )

    # ==================== 错题集操作 ====================

    def add_wrong_answer(self, vocab_id: int):
        """添加错题记录"""
        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # 检查是否已存在
            cursor.execute('SELECT id, wrong_count FROM wrong_answers WHERE vocab_id = ?', (vocab_id,))
            existing = cursor.fetchone()

            if existing:
                # 更新错误次数
                cursor.execute('''
                    UPDATE wrong_answers
                    SET wrong_count = wrong_count + 1, last_wrong_at = ?, is_resolved = 0
                    WHERE vocab_id = ?
                ''', (now, vocab_id))
            else:
                # 新增记录
                cursor.execute('''
                    INSERT INTO wrong_answers (vocab_id, wrong_count, last_wrong_at, is_resolved)
                    VALUES (?, 1, ?, 0)
                ''', (vocab_id, now))
            conn.commit()

    def resolve_wrong_answer(self, vocab_id: int):
        """标记错题为已解决（答对后）"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE wrong_answers SET is_resolved = 1 WHERE vocab_id = ?
            ''', (vocab_id,))
            conn.commit()

    def get_wrong_answers(self, include_resolved: bool = False) -> List[Vocabulary]:
        """获取错题列表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if include_resolved:
                cursor.execute('''
                    SELECT v.*, wa.wrong_count, wa.last_wrong_at, wa.is_resolved
                    FROM wrong_answers wa
                    JOIN vocabulary v ON wa.vocab_id = v.id
                    ORDER BY wa.last_wrong_at DESC
                ''')
            else:
                cursor.execute('''
                    SELECT v.*, wa.wrong_count, wa.last_wrong_at, wa.is_resolved
                    FROM wrong_answers wa
                    JOIN vocabulary v ON wa.vocab_id = v.id
                    WHERE wa.is_resolved = 0
                    ORDER BY wa.last_wrong_at DESC
                ''')

            results = []
            for row in cursor.fetchall():
                vocab = self._row_to_vocabulary(row)
                vocab.wrong_count = row['wrong_count']
                vocab.is_resolved = row['is_resolved']
                results.append(vocab)
            return results

    def get_wrong_answer_count(self) -> int:
        """获取未解决的错题数量"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM wrong_answers WHERE is_resolved = 0')
            return cursor.fetchone()[0]

    def clear_wrong_answers(self):
        """清空错题集"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM wrong_answers')
            conn.commit()
