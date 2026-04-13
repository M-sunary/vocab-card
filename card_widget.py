"""
卡片UI组件 - 输入验证模式 + 语音朗读
"""
import re
import subprocess
import platform
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QLineEdit, QScrollArea
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt5.QtGui import QFont, QKeyEvent

from models import Vocabulary
from spaced_repetition import QUALITY_HARD, QUALITY_GOOD, QUALITY_EASY


def normalize_answer(text: str) -> str:
    """标准化答案用于比较"""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s']", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


def check_answer(user_input: str, correct_answer: str) -> tuple:
    """
    检查答案
    返回: (is_correct, quality, feedback)
    只忽略大小写和标点符号，不忽略拼写错误
    """
    # 只取下划线范围内的字符（基于正确答案长度）
    # 计算正确答案去掉空格后的实际长度
    correct_answer_no_space = correct_answer.replace(" ", "")

    # 从用户输入中截取相同长度的内容
    user_input_limited = user_input[:len(correct_answer_no_space)]

    user_normalized = normalize_answer(user_input_limited)
    correct_normalized = normalize_answer(correct_answer)

    if not user_normalized:
        return (False, QUALITY_HARD, "请输入答案")

    # 完全匹配（忽略大小写和标点）
    if user_normalized == correct_normalized:
        return (True, QUALITY_EASY, "正确！")

    # 去掉空格后比较（用户可能没输入空格，如 "long time" vs "longtime"）
    user_no_space = user_normalized.replace(" ", "")
    correct_no_space = correct_normalized.replace(" ", "")
    if user_no_space == correct_no_space:
        return (True, QUALITY_GOOD, "正确！")

    # 去掉空格和撇号后比较（如 "whatsup" vs "what's up"）
    user_no_apostrophe = user_no_space.replace("'", "")
    correct_no_apostrophe = correct_no_space.replace("'", "")
    if user_no_apostrophe == correct_no_apostrophe:
        return (True, QUALITY_GOOD, "正确！")

    # 原始输入比较
    if user_input_limited.lower().strip() == correct_answer.lower().strip():
        return (True, QUALITY_EASY, "正确！")

    # 拼写错误 - 不判为正确
    return (False, QUALITY_HARD, "拼写错误")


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


class HintableLineEdit(QLineEdit):
    """支持按 Space 显示首字母提示的输入框"""
    hint_requested = pyqtSignal()  # 按下 Space 时发出信号

    def keyPressEvent(self, event: QKeyEvent):
        """处理按键事件"""
        if event.key() == Qt.Key_Space:
            # 按下 Space 时，显示首字母提示
            self.hint_requested.emit()
            event.accept()  # 阻止默认的空格输入
        else:
            super().keyPressEvent(event)


class SpeakThread(QThread):
    """语音朗读线程"""
    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.text = text

    def run(self):
        """在后台线程执行语音朗读"""
        try:
            if platform.system() == 'Darwin':  # macOS
                # 使用 macOS 自带的 say 命令，Samantha 是英语女声
                subprocess.run(
                    ['say', '-v', 'Samantha', '-r', '180', self.text],
                    check=True,
                    capture_output=True
                )
            elif platform.system() == 'Windows':
                # Windows 使用 PowerShell
                cmd = f'Add-Type -AssemblyName System.Speech; $speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; $speak.Speak("{self.text}")'
                subprocess.run(['powershell', '-Command', cmd], check=True, capture_output=True)
        except Exception as e:
            print(f"语音朗读失败: {e}")


class CardWidget(QWidget):
    """学习卡片组件 - 输入验证模式"""

    review_completed = pyqtSignal(int, int)
    scene_selected = pyqtSignal(str)  # 新增：场景选择信号

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_vocab: Vocabulary = None
        self.is_submitted = False
        self._just_submitted = False  # 防止提交后立即跳转
        self.speak_thread = None
        self.recommend_frame = None  # 推荐场景框
        self._init_ui()

    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # 卡片区域
        self.card_frame = QFrame()
        self.card_frame.setObjectName("cardFrame")
        self.card_frame.setStyleSheet("""
            QFrame#cardFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 12px;
            }
        """)
        self.card_frame.setMinimumHeight(480)

        card_layout = QVBoxLayout(self.card_frame)
        card_layout.setContentsMargins(30, 25, 30, 25)
        card_layout.setSpacing(12)

        # 场景标签
        self.scene_label = QLabel()
        self.scene_label.setAlignment(Qt.AlignCenter)
        self.scene_label.setStyleSheet("color: #888; font-size: 12px;")
        card_layout.addWidget(self.scene_label)

        # 中文含义（问题）
        self.meaning_label = QLabel()
        self.meaning_label.setAlignment(Qt.AlignCenter)
        self.meaning_label.setWordWrap(True)
        self.meaning_label.setFont(QFont("PingFang SC", 28, QFont.Bold))
        self.meaning_label.setStyleSheet("color: #333;")
        card_layout.addWidget(self.meaning_label)

        # 答案提示区域
        hint_widget = QWidget()
        hint_layout = QVBoxLayout(hint_widget)
        hint_layout.setContentsMargins(0, 5, 0, 5)
        hint_layout.setSpacing(6)

        # 类型和首字母提示（同一行）
        type_hint_layout = QHBoxLayout()
        type_hint_layout.setSpacing(15)

        self.type_label = QLabel()  # [单词] 或 [短语]
        self.type_label.setAlignment(Qt.AlignCenter)
        self.type_label.setStyleSheet("""
            QLabel {
                color: white;
                background-color: #2196F3;
                border-radius: 4px;
                padding: 3px 10px;
                font-size: 12px;
            }
        """)
        type_hint_layout.addStretch()
        type_hint_layout.addWidget(self.type_label)

        self.first_letter_label = QLabel()  # 首字母提示
        self.first_letter_label.setAlignment(Qt.AlignCenter)
        self.first_letter_label.setStyleSheet("color: #666; font-size: 13px;")
        type_hint_layout.addWidget(self.first_letter_label)
        type_hint_layout.addStretch()

        hint_layout.addLayout(type_hint_layout)

        card_layout.addWidget(hint_widget)

        # 输入区域
        input_widget = QWidget()
        input_widget.setFixedHeight(60)
        input_layout = QVBoxLayout(input_widget)
        input_layout.setContentsMargins(0, 10, 0, 0)

        # 显示标签（显示：输入的字母 + 剩余下划线）
        self.display_label = QLabel()
        self.display_label.setAlignment(Qt.AlignCenter)
        self.display_label.setStyleSheet("""
            font-size: 26px;
            font-family: Menlo, Monaco, Courier;
            letter-spacing: 3px;
            color: #333;
        """)
        input_layout.addWidget(self.display_label)

        # 隐藏的输入框（只接收键盘输入）
        self.input_field = HintableLineEdit(input_widget)
        self.input_field.setStyleSheet("background: transparent; border: none; color: transparent;")
        self.input_field.setFixedHeight(0)
        self.input_field.returnPressed.connect(self._submit_answer)
        self.input_field.textChanged.connect(self._on_text_changed)
        self.input_field.hint_requested.connect(self._show_first_letter_hint)

        card_layout.addWidget(input_widget)

        # ========== 结果区域 ==========
        self.result_frame = QFrame()
        self.result_frame.setObjectName("resultFrame")
        self.result_frame.setStyleSheet("""
            QFrame#resultFrame {
                background-color: #f8f9fa;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 10px;
            }
        """)

        result_layout = QVBoxLayout(self.result_frame)
        result_layout.setContentsMargins(25, 15, 25, 15)
        result_layout.setSpacing(8)

        # 结果图标和文字
        self.result_label = QLabel()
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setFont(QFont("PingFang SC", 18, QFont.Bold))
        result_layout.addWidget(self.result_label)

        # 正确答案（大字）- 使用系统默认字体避免渲染问题
        self.correct_answer_label = QLabel()
        self.correct_answer_label.setAlignment(Qt.AlignCenter)
        self.correct_answer_label.setWordWrap(True)
        self.correct_answer_label.setMinimumHeight(40)
        font = QFont()
        font.setPointSize(24)
        font.setBold(True)
        self.correct_answer_label.setFont(font)
        self.correct_answer_label.setStyleSheet("color: #1976D2;")
        result_layout.addWidget(self.correct_answer_label)

        # 音标
        self.phonetic_label = QLabel()
        self.phonetic_label.setAlignment(Qt.AlignCenter)
        self.phonetic_label.setWordWrap(True)
        font2 = QFont()
        font2.setPointSize(14)
        self.phonetic_label.setFont(font2)
        self.phonetic_label.setStyleSheet("color: #666;")
        result_layout.addWidget(self.phonetic_label)

        # 你的答案（如果错误）
        self.user_answer_label = QLabel()
        self.user_answer_label.setAlignment(Qt.AlignCenter)
        self.user_answer_label.setWordWrap(True)
        self.user_answer_label.setFont(QFont("PingFang SC", 13))
        self.user_answer_label.setStyleSheet("color: #999;")
        result_layout.addWidget(self.user_answer_label)

        # 例句
        self.example_label = QLabel()
        self.example_label.setAlignment(Qt.AlignCenter)
        self.example_label.setWordWrap(True)
        self.example_label.setMinimumHeight(30)
        font3 = QFont()
        font3.setPointSize(13)
        font3.setItalic(True)
        self.example_label.setFont(font3)
        self.example_label.setStyleSheet("color: #555; padding: 5px;")
        result_layout.addWidget(self.example_label)

        # 朗读按钮
        speak_layout = QHBoxLayout()
        self.speak_btn = QPushButton("🔊 朗读")
        self.speak_btn.setFixedHeight(36)
        self.speak_btn.setFixedWidth(100)
        self.speak_btn.setFont(QFont("PingFang SC", 12))
        self.speak_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:pressed {
                background-color: #E65100;
            }
        """)
        self.speak_btn.clicked.connect(self._speak_word)
        speak_layout.addStretch()
        speak_layout.addWidget(self.speak_btn)
        speak_layout.addStretch()
        result_layout.addLayout(speak_layout)

        self.result_frame.hide()
        card_layout.addWidget(self.result_frame)

        card_layout.addStretch()
        layout.addWidget(self.card_frame)

        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        # 提交按钮
        self.submit_btn = QPushButton("提交")
        self.submit_btn.setFixedHeight(50)
        self.submit_btn.setFixedWidth(150)
        self.submit_btn.setFont(QFont("PingFang SC", 14))
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
        """)
        self.submit_btn.clicked.connect(self._submit_answer)
        button_layout.addWidget(self.submit_btn, alignment=Qt.AlignCenter)

        # 下一个按钮
        self.next_btn = QPushButton("下一个 →")
        self.next_btn.setFixedHeight(50)
        self.next_btn.setFixedWidth(150)
        self.next_btn.setFont(QFont("PingFang SC", 14))
        self.next_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
        """)
        self.next_btn.clicked.connect(self._go_next)
        self.next_btn.hide()
        button_layout.addWidget(self.next_btn, alignment=Qt.AlignCenter)

        layout.addLayout(button_layout)

        # 提示标签
        self.hint_label = QLabel("按 Enter 提交答案")
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setStyleSheet("color: #999; font-size: 11px;")
        layout.addWidget(self.hint_label)

        self.current_quality = QUALITY_HARD

    def set_vocabulary(self, vocab: Vocabulary):
        """设置当前词汇"""
        self.current_vocab = vocab
        self.is_submitted = False
        self._just_submitted = False  # 重置标记
        self.current_quality = QUALITY_HARD

        # 清除推荐框
        if self.recommend_frame:
            self.recommend_frame.hide()
            self.recommend_frame.deleteLater()
            self.recommend_frame = None

        # 更新显示
        self.scene_label.setText(f"📍 {vocab.scene}")
        self.meaning_label.setText(vocab.meaning)
        self.meaning_label.setStyleSheet("color: #333;")

        # 生成答案提示
        word = vocab.word
        has_space = ' ' in word

        # 类型标签
        if has_space:
            word_count = len(word.split())
            self.type_label.setText(f"短语 · {word_count}词")
            self.type_label.setStyleSheet("""
                QLabel {
                    color: white;
                    background-color: #9C27B0;
                    border-radius: 4px;
                    padding: 3px 10px;
                    font-size: 12px;
                }
            """)
        else:
            self.type_label.setText(f"单词 · {len(word)}字母")
            self.type_label.setStyleSheet("""
                QLabel {
                    color: white;
                    background-color: #2196F3;
                    border-radius: 4px;
                    padding: 3px 10px;
                    font-size: 12px;
                }
            """)

        # 首字母提示
        first_letter = word[0].upper()
        self.first_letter_label.setText(f"首字母: {first_letter}")

        # 显示提示标签
        self.type_label.show()
        self.first_letter_label.hide()  # 默认隐藏首字母提示，用户按 Tab 才显示

        # 初始显示下划线
        self.display_label.setStyleSheet("""
            font-size: 26px;
            font-family: Menlo, Monaco, Courier;
            letter-spacing: 3px;
            color: #333;
        """)
        self._update_display("")

        # 重置输入框
        self.input_field.clear()
        self.input_field.setEnabled(True)
        self.display_label.show()
        self.input_field.setFocus()
        self.hint_label.setText("按 Space 获得首字母提示 | 按 Enter 提交答案")

    def _on_text_changed(self, text):
        """输入变化时更新显示"""
        self._update_display(text)

    def _show_first_letter_hint(self):
        """显示首字母提示（当用户按下 Space 时调用）"""
        if not self.is_submitted:
            self.first_letter_label.show()
            self.hint_label.setText("按 Enter 提交答案")

    def _update_display(self, text):
        """更新显示：输入的字母 + 剩余下划线"""
        if self.current_vocab is None:
            return

        word = self.current_vocab.word

        # 构建显示字符串 - 每个单词的字符连在一起，单词之间用空格分隔
        result_parts = []
        input_index = 0

        for w in word.split():
            word_chars = []
            for c in w:
                if c == "'":
                    word_chars.append("'")
                elif input_index < len(text):
                    word_chars.append(text[input_index])
                    input_index += 1
                else:
                    word_chars.append('_')
            # 同一单词内字符连在一起，不加空格
            result_parts.append(''.join(word_chars))

        # 单词之间用3个空格分隔
        self.display_label.setText('   '.join(result_parts))

        # 隐藏结果
        self.result_frame.hide()

        # 按钮状态
        self.submit_btn.show()
        self.submit_btn.setEnabled(True)
        self.next_btn.hide()

        # 用户开始输入时，隐藏首字母提示（除非是空输入）
        if text:
            self.first_letter_label.hide()
            self.hint_label.setText("按 Enter 提交答案")
        else:
            # 输入为空时，恢复默认提示
            self.hint_label.setText("按 Space 获得首字母提示 | 按 Enter 提交答案")

    def _generate_format_hint(self, word: str) -> str:
        """生成格式提示字符串"""
        if ' ' in word:
            # 短语：显示每个单词的长度
            parts = word.split()
            hints = []
            for part in parts:
                # 过滤掉标点符号计算长度
                clean_part = ''.join(c for c in part if c.isalnum() or c == "'")
                hints.append('_' * len(clean_part))
            return '   '.join(hints)  # 单词之间用3个空格分隔
        else:
            # 单词：显示下划线，字母间有空格
            return ' '.join(['_'] * len(word))

    def _submit_answer(self):
        """提交答案"""
        if self.current_vocab is None or self.is_submitted:
            return

        user_input = self.input_field.text()
        correct_answer = self.current_vocab.word

        # 检查答案
        is_correct, quality, feedback = check_answer(user_input, correct_answer)
        self.current_quality = quality
        self.is_submitted = True
        self._just_submitted = True  # 标记刚刚提交，防止立即跳转

        # 禁用输入
        self.input_field.setEnabled(False)

        # 更新显示样式
        if is_correct:
            self.display_label.setStyleSheet("""
                font-size: 26px;
                font-family: Menlo, Monaco, Courier;
                letter-spacing: 3px;
                color: #4CAF50;
            """)
            self.result_label.setText("✓ " + feedback)
            self.result_label.setStyleSheet("color: #4CAF50;")
            self.result_frame.setStyleSheet("""
                QFrame#resultFrame {
                    background-color: #E8F5E9;
                    border: 1px solid #4CAF50;
                    border-radius: 8px;
                    margin-top: 10px;
                }
            """)
        else:
            self.display_label.setStyleSheet("""
                font-size: 26px;
                font-family: Menlo, Monaco, Courier;
                letter-spacing: 3px;
                color: #f44336;
                text-decoration: line-through;
            """)
            self.result_label.setText("✗ " + feedback)
            self.result_label.setStyleSheet("color: #f44336;")
            self.result_frame.setStyleSheet("""
                QFrame#resultFrame {
                    background-color: #FFEBEE;
                    border: 1px solid #f44336;
                    border-radius: 8px;
                    margin-top: 10px;
                }
            """)

        # 显示正确答案
        self.correct_answer_label.setText(correct_answer)
        self.phonetic_label.setText(self.current_vocab.phonetic)

        # 你的答案
        if user_input.strip() and not is_correct:
            self.user_answer_label.setText(f"你的答案：{user_input}")
            self.user_answer_label.show()
        else:
            self.user_answer_label.hide()

        # 例句
        self.example_label.setText(f"📝 {self.current_vocab.example}")

        # 显示结果区域
        self.result_frame.show()

        # 切换按钮
        self.submit_btn.hide()
        self.next_btn.show()
        self.next_btn.setFocus()

        self.hint_label.setText("按 Enter 继续 | 按 S 朗读")

        # 自动朗读
        self._speak_word()

    def _speak_word(self):
        """语音朗读"""
        if self.current_vocab is None:
            return

        # 朗读单词/短语
        text = self.current_vocab.word
        self.speak_thread = SpeakThread(text, self)
        self.speak_thread.start()

    def _go_next(self):
        """进入下一个"""
        if self.current_vocab is None:
            return
        self.review_completed.emit(self.current_vocab.id, self.current_quality)

    def keyPressEvent(self, event):
        """键盘快捷键"""
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if not self.is_submitted:
                self._submit_answer()
            elif self._just_submitted:
                # 刚提交完，忽略这次 Enter，重置标记
                self._just_submitted = False
            else:
                # 用户再次按 Enter，才跳转下一个
                self._go_next()
        elif event.key() == Qt.Key_S and self.is_submitted:
            self._speak_word()
        else:
            super().keyPressEvent(event)

    def show_empty_state(self, message: str = "没有需要复习的词汇", stats: dict = None, recommended_scenes: list = None):
        """显示空状态，可选显示统计和推荐场景"""
        self.current_vocab = None
        self.scene_label.setText("")
        self.type_label.hide()
        self.first_letter_label.hide()
        self.display_label.hide()
        self.result_frame.hide()
        self.submit_btn.hide()
        self.next_btn.hide()

        # 构建完成消息
        if stats:
            completion_text = f"""
            <div style='text-align: center;'>
                <p style='font-size: 24px; color: #4CAF50; margin-bottom: 10px;'>🎉 {message}</p>
                <p style='font-size: 14px; color: #666;'>
                    本次学习：正确 <span style='color: #4CAF50; font-weight: bold;'>{stats.get('correct', 0)}</span> 个，
                    错误 <span style='color: #f44336; font-weight: bold;'>{stats.get('wrong', 0)}</span> 个
                </p>
            </div>
            """
            self.meaning_label.setText(completion_text)
            self.meaning_label.setTextFormat(Qt.RichText)
            self.meaning_label.setStyleSheet("color: #333;")
        else:
            self.meaning_label.setText(message)
            self.meaning_label.setTextFormat(Qt.PlainText)
            self.meaning_label.setStyleSheet("color: #999;")

        # 清除旧的推荐按钮
        if hasattr(self, 'recommend_frame') and self.recommend_frame:
            self.recommend_frame.hide()
            self.recommend_frame.deleteLater()
            self.recommend_frame = None

        # 显示推荐场景
        if recommended_scenes and len(recommended_scenes) > 0:
            self.recommend_frame = QFrame()
            self.recommend_frame.setStyleSheet("""
                QFrame {
                    background-color: #f5f5f5;
                    border: 1px solid #e0e0e0;
                    border-radius: 8px;
                    margin-top: 15px;
                }
            """)

            recommend_layout = QVBoxLayout(self.recommend_frame)
            recommend_layout.setContentsMargins(20, 15, 20, 15)
            recommend_layout.setSpacing(10)

            # 标题
            title = QLabel("📚 继续学习其他场景")
            title.setAlignment(Qt.AlignCenter)
            title.setStyleSheet("color: #333; font-size: 14px; font-weight: bold; border: none; background: transparent;")
            recommend_layout.addWidget(title)

            # 场景按钮（每行最多3个）
            row_layout = None
            for i, scene_info in enumerate(recommended_scenes[:6]):  # 最多显示6个
                if i % 3 == 0:
                    row_layout = QHBoxLayout()
                    row_layout.setSpacing(10)
                    recommend_layout.addLayout(row_layout)

                scene_name = scene_info['scene']
                count = scene_info['count']

                btn = QPushButton(f"{scene_name}\n({count}词)")
                btn.setFixedHeight(60)
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: white;
                        color: #333;
                        border: 1px solid #e0e0e0;
                        border-radius: 6px;
                        font-size: 12px;
                        padding: 5px;
                    }
                    QPushButton:hover {
                        background-color: #E3F2FD;
                        border-color: #2196F3;
                    }
                """)
                btn.clicked.connect(lambda checked, s=scene_name: self._on_scene_clicked(s))
                row_layout.addWidget(btn)

            # 补齐最后一行
            if row_layout and len(recommended_scenes) % 3 != 0:
                for _ in range(3 - len(recommended_scenes) % 3):
                    spacer = QWidget()
                    row_layout.addWidget(spacer)

            # 将推荐框添加到卡片布局
            self.card_frame.layout().addWidget(self.recommend_frame)

            self.hint_label.setText("点击场景按钮继续学习")
        else:
            self.hint_label.setText("所有场景已学完，明天再来！")

    def _on_scene_clicked(self, scene: str):
        """场景按钮点击"""
        self.scene_selected.emit(scene)

    def focusInEvent(self, event):
        """获得焦点时，聚焦到输入框"""
        super().focusInEvent(event)
        if not self.is_submitted and self.input_field.isVisible():
            self.input_field.setFocus()
