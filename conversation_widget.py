"""
对话训练UI组件 - 优化版
内联输入框设计，用户可直接在空格处填写答案
"""
import subprocess
import platform
import re
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QLineEdit, QScrollArea, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QFont

from models import Conversation, ConversationLine
from conversation_modes import (
    ConversationModeManager, FillBlankMode, RolePlayMode, TranslateMode,
    normalize_answer, calculate_similarity
)


class SpeakThread(QThread):
    """语音朗读线程"""
    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.text = text

    def run(self):
        try:
            if platform.system() == 'Darwin':
                subprocess.run(
                    ['say', '-v', 'Samantha', '-r', '180', self.text],
                    check=True, capture_output=True
                )
            elif platform.system() == 'Windows':
                cmd = f'Add-Type -AssemblyName System.Speech; $speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; $speak.Speak("{self.text}")'
                subprocess.run(['powershell', '-Command', cmd], check=True, capture_output=True)
        except Exception as e:
            print(f"语音朗读失败: {e}")


class InlineInputField(QLineEdit):
    """内联输入框"""
    def __init__(self, blank_index: int, answer: str, parent=None):
        super().__init__(parent)
        self.blank_index = blank_index
        self.correct_answer = answer
        self.setFixedWidth(max(80, len(answer) * 12))
        self.setFixedHeight(28)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("""
            QLineEdit {
                border: 2px solid #2196F3;
                border-radius: 4px;
                background-color: #fff;
                font-size: 14px;
                font-weight: bold;
                padding: 2px 5px;
            }
            QLineEdit:focus {
                border: 2px solid #1976D2;
                background-color: #E3F2FD;
            }
        """)
        self.setPlaceholderText(f"空格{blank_index + 1}")


class ConversationWidget(QWidget):
    """对话训练组件 - 优化版"""

    training_completed = pyqtSignal(int, int, str)  # (conversation_id, score, mode)
    back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_conversation: Conversation = None
        self.current_mode: str = ConversationModeManager.MODE_FILL_BLANK
        self.current_line_index: int = 0
        self.total_score: int = 0
        self.answered_count: int = 0
        self.mode_manager = ConversationModeManager()
        self.speak_thread = None
        self.line_widgets = []
        self.current_inputs = []  # 当前行的输入框列表
        self.current_blanks = []  # 当前行的空格信息
        self._init_ui()

    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # 顶部导航栏
        self._create_nav_bar(layout)

        # 对话标题区域
        self._create_title_area(layout)

        # 对话内容区域（可滚动）
        self._create_conversation_area(layout)

        # 提示和结果区域
        self._create_hint_area(layout)

        # 进度和按钮
        self._create_bottom_area(layout)

    def _create_nav_bar(self, parent_layout):
        """创建导航栏"""
        nav_frame = QFrame()
        nav_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)

        nav_layout = QHBoxLayout(nav_frame)
        nav_layout.setContentsMargins(15, 10, 15, 10)

        # 返回按钮
        self.back_btn = QPushButton("← 返回")
        self.back_btn.setFixedHeight(36)
        self.back_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 0 15px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #eee; }
        """)
        self.back_btn.clicked.connect(self.back_requested.emit)
        nav_layout.addWidget(self.back_btn)

        nav_layout.addStretch()

        # 场景标签
        self.scene_label = QLabel()
        self.scene_label.setStyleSheet("color: #666; font-size: 14px; border: none;")
        nav_layout.addWidget(self.scene_label)

        nav_layout.addStretch()

        # 难度显示
        self.difficulty_label = QLabel()
        self.difficulty_label.setStyleSheet("color: #FF9800; font-size: 14px; border: none;")
        nav_layout.addWidget(self.difficulty_label)

        # 模式标签
        self.mode_label = QLabel()
        self.mode_label.setStyleSheet("""
            color: white;
            background-color: #9C27B0;
            border-radius: 4px;
            padding: 3px 10px;
            font-size: 12px;
        """)
        nav_layout.addWidget(self.mode_label)

        parent_layout.addWidget(nav_frame)

    def _create_title_area(self, parent_layout):
        """创建标题区域"""
        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setFont(QFont("PingFang SC", 18, QFont.Bold))
        self.title_label.setStyleSheet("color: #333; margin: 10px 0;")
        parent_layout.addWidget(self.title_label)

    def _create_conversation_area(self, parent_layout):
        """创建对话内容区域"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: white;
            }
        """)
        scroll.setMinimumHeight(350)

        self.conversation_container = QWidget()
        self.conversation_container.setStyleSheet("background-color: white;")
        self.conversation_layout = QVBoxLayout(self.conversation_container)
        self.conversation_layout.setContentsMargins(15, 15, 15, 15)
        self.conversation_layout.setSpacing(12)

        scroll.setWidget(self.conversation_container)
        parent_layout.addWidget(scroll, 1)

    def _create_hint_area(self, parent_layout):
        """创建提示区域"""
        self.hint_frame = QFrame()
        self.hint_frame.setStyleSheet("""
            QFrame {
                background-color: #FFF3E0;
                border: 1px solid #FFB74D;
                border-radius: 8px;
            }
        """)

        hint_layout = QVBoxLayout(self.hint_frame)
        hint_layout.setContentsMargins(15, 12, 15, 12)
        hint_layout.setSpacing(8)

        # 提示标签
        self.hint_label = QLabel()
        self.hint_label.setWordWrap(True)
        self.hint_label.setStyleSheet("font-size: 13px; color: #E65100; border: none; background: transparent;")
        hint_layout.addWidget(self.hint_label)

        parent_layout.addWidget(self.hint_frame)

        # 结果区域
        self.result_frame = QFrame()
        self.result_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)

        result_layout = QVBoxLayout(self.result_frame)
        result_layout.setContentsMargins(15, 12, 15, 12)
        result_layout.setSpacing(8)

        # 结果标签
        self.result_label = QLabel()
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setFont(QFont("PingFang SC", 15, QFont.Bold))
        result_layout.addWidget(self.result_label)

        # 正确答案
        self.correct_label = QLabel()
        self.correct_label.setAlignment(Qt.AlignCenter)
        self.correct_label.setWordWrap(True)
        self.correct_label.setStyleSheet("font-size: 14px; color: #1976D2; border: none;")
        result_layout.addWidget(self.correct_label)

        # 朗读按钮
        speak_layout = QHBoxLayout()
        self.speak_btn = QPushButton("🔊 朗读")
        self.speak_btn.setFixedSize(90, 32)
        self.speak_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #F57C00; }
        """)
        self.speak_btn.clicked.connect(self._speak_current)
        speak_layout.addStretch()
        speak_layout.addWidget(self.speak_btn)
        speak_layout.addStretch()
        result_layout.addLayout(speak_layout)

        self.result_frame.hide()
        parent_layout.addWidget(self.result_frame)

    def _create_bottom_area(self, parent_layout):
        """创建底部区域"""
        bottom_frame = QFrame()
        bottom_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)

        bottom_layout = QHBoxLayout(bottom_frame)
        bottom_layout.setContentsMargins(20, 12, 20, 12)

        # 进度标签
        self.progress_label = QLabel("进度: 0/0")
        self.progress_label.setStyleSheet("color: #666; font-size: 14px; border: none;")
        bottom_layout.addWidget(self.progress_label)

        bottom_layout.addStretch()

        # 跳过按钮
        self.skip_btn = QPushButton("跳过")
        self.skip_btn.setFixedSize(70, 36)
        self.skip_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                border: 1px solid #ddd;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #eee; }
        """)
        self.skip_btn.clicked.connect(self._skip_line)
        bottom_layout.addWidget(self.skip_btn)

        # 提交按钮
        self.submit_btn = QPushButton("提交")
        self.submit_btn.setFixedSize(90, 36)
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #1976D2; }
        """)
        self.submit_btn.clicked.connect(self._submit_answer)
        bottom_layout.addWidget(self.submit_btn)

        # 下一个按钮
        self.next_btn = QPushButton("下一句 →")
        self.next_btn.setFixedSize(90, 36)
        self.next_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #388E3C; }
        """)
        self.next_btn.clicked.connect(self._go_next)
        self.next_btn.hide()
        bottom_layout.addWidget(self.next_btn)

        parent_layout.addWidget(bottom_frame)

    def set_conversation(self, conversation: Conversation, mode: str = None):
        """设置当前对话"""
        self.current_conversation = conversation
        self.current_mode = mode or self.mode_manager.determine_mode(
            conversation.scene, conversation.difficulty
        )
        self.current_line_index = 0
        self.total_score = 0
        self.answered_count = 0

        # 更新显示
        self.scene_label.setText(f"场景: {conversation.scene}")
        self.title_label.setText(f"📍 {conversation.title}")
        self._update_difficulty_display()
        self._update_mode_display()
        self._render_conversation()
        self._update_progress()

    def _update_difficulty_display(self):
        """更新难度显示"""
        if self.current_conversation:
            stars = "★" * self.current_conversation.difficulty + "☆" * (3 - self.current_conversation.difficulty)
            self.difficulty_label.setText(f"难度: {stars}")

    def _update_mode_display(self):
        """更新模式显示"""
        mode_names = {
            ConversationModeManager.MODE_FILL_BLANK: "填空模式",
            ConversationModeManager.MODE_ROLE_PLAY: "角色扮演",
            ConversationModeManager.MODE_TRANSLATE: "翻译模式"
        }
        self.mode_label.setText(mode_names.get(self.current_mode, "填空模式"))

    def _render_conversation(self):
        """渲染对话内容"""
        # 清除旧内容
        while self.conversation_layout.count():
            item = self.conversation_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.line_widgets = []
        self.current_inputs = []

        if not self.current_conversation:
            return

        # 渲染每行对话
        for i, line in enumerate(self.current_conversation.lines):
            line_widget = self._create_line_widget(line, i)
            self.line_widgets.append(line_widget)
            self.conversation_layout.addWidget(line_widget)

        self.conversation_layout.addStretch()

        # 聚焦第一个输入框
        if self.current_inputs:
            self.current_inputs[0].setFocus()

    def _create_line_widget(self, line: ConversationLine, index: int) -> QFrame:
        """创建单行对话组件"""
        frame = QFrame()
        is_current = (index == self.current_line_index)
        is_past = (index < self.current_line_index)

        # 根据角色和状态设置样式
        if line.role == 'A':
            if is_current:
                bg_color = "#E3F2FD"
                border_color = "#2196F3"
            elif is_past:
                bg_color = "#f0f0f0"
                border_color = "#ccc"
            else:
                bg_color = "#fafafa"
                border_color = "#e0e0e0"
        else:
            if is_current:
                bg_color = "#E8F5E9"
                border_color = "#4CAF50"
            elif is_past:
                bg_color = "#f0f0f0"
                border_color = "#ccc"
            else:
                bg_color = "#fafafa"
                border_color = "#e0e0e0"

        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border: 2px solid {border_color};
                border-radius: 10px;
            }}
        """)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(8)

        # 角色标识
        role_icon = '👤' if line.role == 'A' else '👥'
        role_label = QLabel(f"{role_icon} {line.role}:")
        role_label.setStyleSheet("font-weight: bold; color: #555; font-size: 12px; border: none; background: transparent;")
        layout.addWidget(role_label)

        # 英文内容 - 根据状态显示
        english_widget = self._create_english_content(line, index, is_current, is_past)
        layout.addWidget(english_widget)

        # 中文翻译
        chinese_label = QLabel(line.chinese)
        chinese_label.setWordWrap(True)
        chinese_label.setStyleSheet("font-size: 12px; color: #888; border: none; background: transparent;")
        layout.addWidget(chinese_label)

        return frame

    def _create_english_content(self, line: ConversationLine, index: int, is_current: bool, is_past: bool) -> QWidget:
        """创建英文内容组件"""
        container = QWidget()
        container.setStyleSheet("background: transparent;")

        if is_past:
            # 已完成：直接显示完整文本
            layout = QHBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            label = QLabel(line.english)
            label.setWordWrap(True)
            label.setStyleSheet("font-size: 15px; color: #333; border: none; background: transparent;")
            layout.addWidget(label)
            return container

        if not is_current:
            # 未来行：显示灰色文本或隐藏
            layout = QHBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            label = QLabel(line.english)
            label.setWordWrap(True)
            label.setStyleSheet("font-size: 15px; color: #999; border: none; background: transparent;")
            layout.addWidget(label)
            return container

        # 当前行：根据模式创建内联输入
        if self.current_mode == ConversationModeManager.MODE_FILL_BLANK:
            return self._create_fill_blank_content(line)
        elif self.current_mode == ConversationModeManager.MODE_ROLE_PLAY:
            if line.role == 'B':  # 用户扮演B角色
                return self._create_full_input_content(line)
            else:
                layout = QHBoxLayout(container)
                layout.setContentsMargins(0, 0, 0, 0)
                label = QLabel(line.english)
                label.setWordWrap(True)
                label.setStyleSheet("font-size: 15px; color: #333; border: none; background: transparent;")
                layout.addWidget(label)
                return container
        else:  # translate mode
            return self._create_full_input_content(line)

    def _create_fill_blank_content(self, line: ConversationLine) -> QWidget:
        """创建填空模式内容 - 内联输入框"""
        container = QWidget()
        container.setStyleSheet("background: transparent;")

        # 使用 flow layout 模拟
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        # 解析文本中的空格
        text = line.english
        blanks = []

        # 找出需要填空的关键词位置
        words = text.split()
        blank_positions = set(line.blank_positions) if line.blank_positions else set()

        # 如果有关键词，根据关键词生成空格
        if line.key_words:
            for keyword in line.key_words:
                keyword_words = keyword.lower().split()
                for i, word in enumerate(words):
                    clean_word = re.sub(r'[^\w\s\']', '', word.lower())
                    if clean_word == keyword_words[0].lower():
                        # 检查是否完整匹配多词关键词
                        match = True
                        for j, kw in enumerate(keyword_words):
                            if i + j >= len(words):
                                match = False
                                break
                            if re.sub(r'[^\w\s\']', '', words[i + j].lower()) != kw.lower():
                                match = False
                                break
                        if match:
                            for j in range(len(keyword_words)):
                                blank_positions.add(i + j)

        # 构建显示
        self.current_inputs = []
        self.current_blanks = []

        for i, word in enumerate(words):
            if i in blank_positions:
                # 创建输入框
                input_field = InlineInputField(len(self.current_inputs), word)
                input_field.returnPressed.connect(self._submit_answer)
                self.current_inputs.append(input_field)
                self.current_blanks.append({'position': i, 'answer': word})
                layout.addWidget(input_field)
            else:
                # 普通文本
                label = QLabel(word)
                label.setStyleSheet("font-size: 15px; color: #333; border: none; background: transparent;")
                layout.addWidget(label)

        layout.addStretch()

        # 更新提示
        blank_count = len(self.current_inputs)
        if blank_count > 0:
            self.hint_label.setText(f"💡 请填写 {blank_count} 个空格，按 Tab 切换，Enter 提交")
            self.hint_frame.show()
        else:
            self.hint_frame.hide()

        return container

    def _create_full_input_content(self, line: ConversationLine) -> QWidget:
        """创建完整输入内容（角色扮演/翻译模式）"""
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # 创建单个大输入框
        input_field = QLineEdit()
        input_field.setPlaceholderText("请输入你的回答...")
        input_field.setMinimumHeight(40)
        input_field.setStyleSheet("""
            QLineEdit {
                border: 2px solid #2196F3;
                border-radius: 6px;
                background-color: white;
                font-size: 15px;
                padding: 8px 12px;
            }
            QLineEdit:focus {
                border: 2px solid #1976D2;
                background-color: #E3F2FD;
            }
        """)
        input_field.returnPressed.connect(self._submit_answer)

        self.current_inputs = [input_field]
        self.current_blanks = [{'position': 0, 'answer': line.english}]

        layout.addWidget(input_field)

        # 更新提示
        if self.current_mode == ConversationModeManager.MODE_ROLE_PLAY:
            self.hint_label.setText(f"💡 你扮演 B 角色，请用英语回复")
        else:
            self.hint_label.setText(f"💡 请将中文翻译成英文")
        self.hint_frame.show()

        return container

    def _update_progress(self):
        """更新进度"""
        if not self.current_conversation:
            return

        lines = self.current_conversation.lines
        total = sum(1 for l in lines if self._should_answer_line(l))
        self.progress_label.setText(f"进度: {self.answered_count}/{total}")

    def _should_answer_line(self, line: ConversationLine) -> bool:
        """判断当前行是否需要用户回答"""
        if self.current_mode == ConversationModeManager.MODE_FILL_BLANK:
            return bool(line.key_words) or bool(line.blank_positions)
        elif self.current_mode == ConversationModeManager.MODE_ROLE_PLAY:
            return line.role == 'B'
        else:  # translate
            return True

    def _submit_answer(self):
        """提交答案"""
        if not self.current_conversation or not self.current_inputs:
            return

        if self.current_line_index >= len(self.current_conversation.lines):
            return

        current_line = self.current_conversation.lines[self.current_line_index]

        # 收集所有输入
        user_answers = [inp.text().strip() for inp in self.current_inputs]

        # 检查是否有空答案
        if not any(user_answers):
            return

        # 检查答案
        if self.current_mode == ConversationModeManager.MODE_FILL_BLANK:
            is_correct, score, feedback, details = self._check_fill_blank_answers(user_answers)
        else:
            # 角色扮演或翻译模式
            full_answer = user_answers[0] if user_answers else ""
            if self.current_mode == ConversationModeManager.MODE_ROLE_PLAY:
                is_correct, score, feedback = RolePlayMode.check_answer(full_answer, current_line)
            else:
                is_correct, score, feedback = TranslateMode.check_answer(full_answer, current_line)
            details = []

        self.total_score += score
        self.answered_count += 1

        # 显示结果
        self._show_result(is_correct, score, feedback, current_line, details)

    def _check_fill_blank_answers(self, user_answers: list):
        """检查填空答案"""
        correct_count = 0
        details = []

        for i, (user_ans, blank_info) in enumerate(zip(user_answers, self.current_blanks)):
            correct_ans = blank_info['answer']
            # 只取下划线范围内的字符（基于正确答案长度）
            user_ans_limited = user_ans[:len(correct_ans)]
            # 标准化比较（忽略标点和大小写）
            user_clean = re.sub(r'[^\w\s\']', '', user_ans_limited.lower().strip())
            correct_clean = re.sub(r'[^\w\s\']', '', correct_ans.lower().strip())

            is_match = user_clean == correct_clean
            if is_match:
                correct_count += 1
                details.append({'correct': True, 'user': user_ans, 'expected': correct_ans})
                # 更新输入框样式为正确
                if i < len(self.current_inputs):
                    self.current_inputs[i].setStyleSheet("""
                        QLineEdit {
                            border: 2px solid #4CAF50;
                            border-radius: 4px;
                            background-color: #E8F5E9;
                            font-size: 14px;
                            font-weight: bold;
                            color: #2E7D32;
                        }
                    """)
            else:
                details.append({'correct': False, 'user': user_ans, 'expected': correct_ans})
                # 更新输入框样式为错误
                if i < len(self.current_inputs):
                    self.current_inputs[i].setStyleSheet("""
                        QLineEdit {
                            border: 2px solid #f44336;
                            border-radius: 4px;
                            background-color: #FFEBEE;
                            font-size: 14px;
                            font-weight: bold;
                            color: #C62828;
                        }
                    """)

        total = len(self.current_blanks)
        score = int(correct_count / total * 100) if total > 0 else 0

        if correct_count == total:
            return (True, 100, "全部正确！", details)
        elif correct_count > 0:
            return (False, score, f"答对 {correct_count}/{total}", details)
        else:
            return (False, 0, "全部错误", details)

    def _show_result(self, is_correct: bool, score: int, feedback: str, line: ConversationLine, details: list = None):
        """显示答题结果"""
        # 禁用输入
        for inp in self.current_inputs:
            inp.setEnabled(False)

        if is_correct:
            self.result_label.setText(f"✓ {feedback} (+{score}分)")
            self.result_label.setStyleSheet("color: #4CAF50; border: none;")
            self.result_frame.setStyleSheet("""
                QFrame {
                    background-color: #E8F5E9;
                    border: 1px solid #4CAF50;
                    border-radius: 8px;
                }
            """)
        else:
            self.result_label.setText(f"✗ {feedback} (+{score}分)")
            self.result_label.setStyleSheet("color: #f44336; border: none;")
            self.result_frame.setStyleSheet("""
                QFrame {
                    background-color: #FFEBEE;
                    border: 1px solid #f44336;
                    border-radius: 8px;
                }
            """)

        # 显示正确答案
        if self.current_mode == ConversationModeManager.MODE_FILL_BLANK and details:
            wrong_items = [d for d in details if not d['correct']]
            if wrong_items:
                corrections = [f"「{d['user'] or '空'}」→「{d['expected']}」" for d in wrong_items]
                self.correct_label.setText("正确答案: " + ", ".join(corrections))
            else:
                self.correct_label.setText("")
        else:
            self.correct_label.setText(f"标准答案：{line.english}")

        self.result_frame.show()
        self.hint_frame.hide()

        # 更新按钮
        self.submit_btn.hide()
        self.skip_btn.hide()
        self.next_btn.show()

        # 自动朗读
        self._speak_current()

    def _speak_current(self):
        """朗读当前行"""
        if self.current_conversation and self.current_line_index < len(self.current_conversation.lines):
            text = self.current_conversation.lines[self.current_line_index].english
            self.speak_thread = SpeakThread(text, self)
            self.speak_thread.start()

    def _skip_line(self):
        """跳过当前行"""
        if self.current_conversation and self.current_line_index < len(self.current_conversation.lines):
            current_line = self.current_conversation.lines[self.current_line_index]
            # 标记为跳过
            for inp in self.current_inputs:
                inp.setStyleSheet("""
                    QLineEdit {
                        border: 2px solid #FF9800;
                        border-radius: 4px;
                        background-color: #FFF3E0;
                        font-size: 14px;
                    }
                """)
                inp.setEnabled(False)
            self._show_result(False, 0, "已跳过", current_line, [])

    def _go_next(self):
        """进入下一行"""
        self.current_line_index += 1

        # 跳过不需要回答的行
        while self.current_line_index < len(self.current_conversation.lines):
            current_line = self.current_conversation.lines[self.current_line_index]
            if self._should_answer_line(current_line):
                break
            self.current_line_index += 1

        if self.current_line_index >= len(self.current_conversation.lines):
            self._show_completion()
            return

        # 重新渲染
        self._render_conversation()
        self._update_progress()

        # 重置状态
        self.result_frame.hide()
        self.hint_frame.show()
        self.submit_btn.show()
        self.skip_btn.show()
        self.next_btn.hide()

    def _show_completion(self):
        """显示完成页面"""
        total_lines = sum(1 for l in self.current_conversation.lines if self._should_answer_line(l))
        avg_score = self.total_score // total_lines if total_lines > 0 else 0

        self.hint_frame.hide()
        self.result_frame.hide()

        # 显示完成信息
        self.title_label.setText(f"🎉 对话训练完成！")

        # 清空对话区域，显示结果
        while self.conversation_layout.count():
            item = self.conversation_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # 添加完成信息
        completion_widget = QFrame()
        completion_widget.setStyleSheet("""
            QFrame {
                background-color: #E8F5E9;
                border: 2px solid #4CAF50;
                border-radius: 12px;
            }
        """)
        completion_layout = QVBoxLayout(completion_widget)
        completion_layout.setContentsMargins(30, 30, 30, 30)
        completion_layout.setSpacing(15)

        # 分数
        score_label = QLabel(f"平均得分")
        score_label.setAlignment(Qt.AlignCenter)
        score_label.setStyleSheet("font-size: 16px; color: #666; border: none;")
        completion_layout.addWidget(score_label)

        score_value = QLabel(f"{avg_score}")
        score_value.setAlignment(Qt.AlignCenter)
        score_value.setFont(QFont("Arial", 48, QFont.Bold))
        score_value.setStyleSheet("color: #4CAF50; border: none;")
        completion_layout.addWidget(score_value)

        # 统计
        stats_label = QLabel(f"完成 {self.answered_count} 个练习")
        stats_label.setAlignment(Qt.AlignCenter)
        stats_label.setStyleSheet("font-size: 14px; color: #888; border: none;")
        completion_layout.addWidget(stats_label)

        self.conversation_layout.addWidget(completion_widget)
        self.conversation_layout.addStretch()

        # 更新进度
        self.progress_label.setText(f"完成: {self.answered_count}/{total_lines}")

        # 隐藏所有按钮
        self.submit_btn.hide()
        self.skip_btn.hide()
        self.next_btn.hide()

        # 发送完成信号
        if self.current_conversation:
            self.training_completed.emit(
                self.current_conversation.id,
                avg_score,
                self.current_mode
            )

    def show_empty_state(self, message: str = "没有可用的对话训练"):
        """显示空状态"""
        self.current_conversation = None
        self.title_label.setText(message)
        self.scene_label.setText("")
        self.difficulty_label.setText("")
        self.mode_label.setText("")

        # 清空对话区域
        while self.conversation_layout.count():
            item = self.conversation_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.hint_frame.hide()
        self.result_frame.hide()
        self.submit_btn.hide()
        self.skip_btn.hide()
        self.next_btn.hide()
        self.progress_label.setText("")
