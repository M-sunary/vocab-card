"""
对话训练模式逻辑
"""
import re
from typing import Tuple, List
from models import ConversationLine


def normalize_answer(text: str) -> str:
    """标准化答案用于比较"""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s']", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


def calculate_similarity(s1: str, s2: str) -> float:
    """计算两个字符串的相似度（0-1），使用编辑距离"""
    if not s1 or not s2:
        return 0.0
    if s1 == s2:
        return 1.0

    len1, len2 = len(s1), len(s2)
    dp = [[0] * (len2 + 1) for _ in range(len1 + 1)]

    for i in range(len1 + 1):
        dp[i][0] = i
    for j in range(len2 + 1):
        dp[0][j] = j

    for i in range(1, len1 + 1):
        for j in range(1, len2 + 1):
            if s1[i-1] == s2[j-1]:
                dp[i][j] = dp[i-1][j-1]
            else:
                dp[i][j] = min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1]) + 1

    distance = dp[len1][len2]
    max_len = max(len1, len2)
    return 1 - (distance / max_len) if max_len > 0 else 0.0


class FillBlankMode:
    """填空模式"""

    @staticmethod
    def generate_blanks(line: ConversationLine) -> Tuple[str, List[dict]]:
        """
        生成填空题
        返回: (display_text, blanks_info)
        """
        words = line.english.split()
        blanks = []
        display_words = []

        for i, word in enumerate(words):
            # 检查是否是关键词的一部分
            is_blank = False
            for keyword in line.key_words:
                keyword_words = keyword.split()
                # 检查当前位置是否匹配关键词开始
                if i + len(keyword_words) <= len(words):
                    match = ' '.join(words[i:i+len(keyword_words)])
                    if normalize_answer(match) == normalize_answer(keyword):
                        is_blank = True
                        break

            if i in line.blank_positions or is_blank:
                blanks.append({
                    'position': i,
                    'answer': word,
                    'hint': word[0] if word else ''
                })
                display_words.append('_____')
            else:
                display_words.append(word)

        return (' '.join(display_words), blanks)

    @staticmethod
    def check_answer(user_input: str, correct_answer: str) -> Tuple[bool, int, str]:
        """检查填空答案"""
        user_normalized = normalize_answer(user_input)
        correct_normalized = normalize_answer(correct_answer)

        if user_normalized == correct_normalized:
            return (True, 100, "正确！")

        similarity = calculate_similarity(user_normalized, correct_normalized)
        if similarity >= 0.8:
            return (True, 80, "基本正确，注意拼写")
        elif similarity >= 0.5:
            return (False, 50, "部分正确")
        else:
            return (False, 0, "错误")


class RolePlayMode:
    """角色扮演模式"""

    def __init__(self, player_role: str = 'B'):
        self.player_role = player_role

    def get_prompt(self, line: ConversationLine) -> str:
        """获取提示信息"""
        if line.role == self.player_role:
            return f"请用英语回复（参考中文：{line.chinese}）"
        return None

    def is_player_turn(self, line: ConversationLine) -> bool:
        """判断是否是玩家回合"""
        return line.role == self.player_role

    @staticmethod
    def check_answer(user_input: str, expected: ConversationLine) -> Tuple[bool, int, str]:
        """检查角色扮演答案"""
        user_normalized = normalize_answer(user_input)
        expected_normalized = normalize_answer(expected.english)

        # 完全匹配
        if user_normalized == expected_normalized:
            return (True, 100, "完美！")

        # 检查关键词是否包含
        keywords_found = 0
        for keyword in expected.key_words:
            if normalize_answer(keyword) in user_normalized:
                keywords_found += 1

        keyword_score = (keywords_found / len(expected.key_words) * 50) if expected.key_words else 25

        # 整体相似度
        similarity = calculate_similarity(user_normalized, expected_normalized)
        similarity_score = similarity * 50

        total_score = int(keyword_score + similarity_score)

        if total_score >= 80:
            return (True, total_score, "很好！表达正确")
        elif total_score >= 50:
            return (False, total_score, "基本正确，可以更自然")
        else:
            return (False, total_score, "需要改进")


class TranslateMode:
    """完整翻译模式"""

    @staticmethod
    def get_prompt(line: ConversationLine) -> str:
        """获取翻译提示"""
        return f"请将以下中文翻译成英文：\n{line.chinese}"

    @staticmethod
    def check_answer(user_input: str, expected: ConversationLine) -> Tuple[bool, int, str]:
        """检查翻译答案"""
        user_normalized = normalize_answer(user_input)
        expected_normalized = normalize_answer(expected.english)

        # 完全匹配
        if user_normalized == expected_normalized:
            return (True, 100, "完美翻译！")

        # 关键词覆盖
        keywords_found = 0
        for keyword in expected.key_words:
            if normalize_answer(keyword) in user_normalized:
                keywords_found += 1

        keyword_coverage = keywords_found / len(expected.key_words) if expected.key_words else 0.5

        # 综合评分
        similarity = calculate_similarity(user_normalized, expected_normalized)
        total_score = int(keyword_coverage * 40 + similarity * 60)

        if total_score >= 85:
            return (True, total_score, "翻译准确！")
        elif total_score >= 60:
            return (True, total_score, "翻译正确，可以更地道")
        elif total_score >= 40:
            return (False, total_score, "部分正确，请参考标准答案")
        else:
            return (False, total_score, "需要重新学习")


class ConversationModeManager:
    """训练模式管理器"""

    MODE_FILL_BLANK = 'fill_blank'
    MODE_ROLE_PLAY = 'role_play'
    MODE_TRANSLATE = 'translate'

    def __init__(self, db=None):
        self.db = db

    def determine_mode(self, scene: str, difficulty: int) -> str:
        """根据用户水平和对话难度确定训练模式"""
        if self.db is None:
            # 默认根据难度选择
            if difficulty == 1:
                return self.MODE_FILL_BLANK
            elif difficulty == 2:
                return self.MODE_ROLE_PLAY
            else:
                return self.MODE_TRANSLATE

        # 获取用户在该场景的词汇掌握情况
        mastery_rate = self._get_scene_mastery(scene)

        # 获取用户在对话训练中的历史表现
        avg_score = self._get_conversation_avg_score(scene)

        # 综合判断
        if mastery_rate < 0.3 or avg_score < 50:
            return self.MODE_FILL_BLANK
        elif mastery_rate < 0.7 or avg_score < 75:
            return self.MODE_ROLE_PLAY
        else:
            return self.MODE_TRANSLATE

    def _get_scene_mastery(self, scene: str) -> float:
        """获取场景词汇掌握率"""
        if self.db is None:
            return 0.5

        stats = self.db.get_statistics()
        total = stats.get('total', 0)
        mastered = stats.get('mastered', 0)

        if total == 0:
            return 0.0
        return mastered / total

    def _get_conversation_avg_score(self, scene: str) -> float:
        """获取对话训练平均分"""
        if self.db is None:
            return 50.0
        return self.db.get_conversation_avg_score(scene)

    def get_mode_handler(self, mode: str):
        """获取模式处理器"""
        if mode == self.MODE_FILL_BLANK:
            return FillBlankMode()
        elif mode == self.MODE_ROLE_PLAY:
            return RolePlayMode()
        elif mode == self.MODE_TRANSLATE:
            return TranslateMode()
        return FillBlankMode()
