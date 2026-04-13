"""
主窗口
"""
import os
from datetime import datetime, date
from typing import List

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QProgressBar, QFrame, QMessageBox, QComboBox, QPushButton,
    QStackedWidget
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from database import Database
from models import Vocabulary, ReviewLog
from card_widget import CardWidget
from dashboard import DashboardWidget
from conversation_widget import ConversationWidget
from settings_widget import SettingsWidget
from vocab_generator_widget import VocabGeneratorWidget
from spaced_repetition import update_vocabulary_after_review, QUALITY_HARD, QUALITY_GOOD


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.db = Database()
        self.review_queue: List[Vocabulary] = []
        self.wrong_queue: List[Vocabulary] = []
        self.current_index = 0
        self.correct_count = 0
        self.wrong_count = 0
        self.is_reinforcing = False
        self.current_scene = "全部场景"

        self._init_data()
        self._init_ui()
        self._show_dashboard()

    def _init_data(self):
        """初始化数据"""
        if self.db.get_vocabulary_count() == 0:
            data_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                'data', 'vocabulary.json'
            )
            if os.path.exists(data_path):
                count = self.db.import_from_json(data_path)
                print(f"已导入 {count} 个词汇")

        # 导入对话数据
        if self.db.get_conversation_count() == 0:
            conv_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                'data', 'conversations.json'
            )
            if os.path.exists(conv_path):
                count = self.db.import_conversations_from_json(conv_path)
                print(f"已导入 {count} 组对话")

    def _init_ui(self):
        """初始化UI"""
        self.setWindowTitle("VocabFlow - 英语学习卡片")
        self.setMinimumSize(700, 850)
        self.resize(750, 920)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 使用 StackedWidget 切换 Dashboard 和学习界面
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)

        # Dashboard 页面
        self.dashboard = DashboardWidget(self.db)
        self.dashboard.start_learning.connect(self._on_start_from_dashboard)
        self.dashboard.start_conversation.connect(self._on_start_conversation)
        self.dashboard.start_wrong_review.connect(self._on_start_wrong_review)
        self.dashboard.open_settings.connect(self._show_settings)
        self.dashboard.open_vocab_generator.connect(self._show_vocab_generator)
        self.stack.addWidget(self.dashboard)

        # 学习页面
        self.learning_page = QWidget()
        self._setup_learning_page()
        self.stack.addWidget(self.learning_page)

        # 对话训练页面
        self.conversation_page = ConversationWidget()
        self.conversation_page.training_completed.connect(self._on_conversation_completed)
        self.conversation_page.back_requested.connect(self._show_dashboard)
        self.stack.addWidget(self.conversation_page)

        # 设置页面
        self.settings_page = SettingsWidget()
        self.settings_page.back_requested.connect(self._show_dashboard)
        self.settings_page.settings_saved.connect(self._on_settings_saved)
        self.stack.addWidget(self.settings_page)

        # 词汇生成页面
        self.vocab_generator_page = VocabGeneratorWidget(self.db)
        self.vocab_generator_page.back_requested.connect(self._show_dashboard)
        self.vocab_generator_page.vocab_generated.connect(self._on_vocab_generated)
        self.stack.addWidget(self.vocab_generator_page)

    def _setup_learning_page(self):
        """设置学习页面"""
        layout = QVBoxLayout(self.learning_page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # 顶部导航栏
        nav_layout = QHBoxLayout()

        # 返回按钮
        back_btn = QPushButton("← 返回主页")
        back_btn.setFixedHeight(36)
        back_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 0 15px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #eee;
            }
        """)
        back_btn.clicked.connect(self._show_dashboard)
        nav_layout.addWidget(back_btn)

        nav_layout.addStretch()

        # 场景选择
        scene_label = QLabel("学习场景：")
        scene_label.setStyleSheet("color: #666; font-size: 13px;")
        nav_layout.addWidget(scene_label)

        self.scene_combo = QComboBox()
        self.scene_combo.setFixedHeight(36)
        self.scene_combo.setMinimumWidth(150)
        self.scene_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 5px 10px;
                background-color: white;
            }
        """)
        self.scene_combo.addItem("全部场景")
        for scene in self.db.get_all_scenes():
            self.scene_combo.addItem(scene)
        self.scene_combo.currentTextChanged.connect(self._on_scene_changed)
        nav_layout.addWidget(self.scene_combo)

        self.start_btn = QPushButton("开始学习")
        self.start_btn.setFixedHeight(36)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 0 20px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #1976D2; }
        """)
        self.start_btn.clicked.connect(self._load_review_queue)
        nav_layout.addWidget(self.start_btn)

        layout.addLayout(nav_layout)

        # 统计区域
        self._create_stats_area(layout)

        # 卡片区域
        self.card_widget = CardWidget()
        self.card_widget.review_completed.connect(self._on_review_completed)
        self.card_widget.scene_selected.connect(self._on_scene_selected)
        self.card_widget.setFocusPolicy(Qt.StrongFocus)
        layout.addWidget(self.card_widget, 1)

        # 进度区域
        self._create_progress_area(layout)

    def _show_dashboard(self):
        """显示 Dashboard"""
        self.dashboard.refresh_data()
        self.stack.setCurrentWidget(self.dashboard)

    def _show_settings(self):
        """显示设置页面"""
        self.stack.setCurrentWidget(self.settings_page)

    def _show_vocab_generator(self):
        """显示词汇生成页面"""
        self.vocab_generator_page.refresh_data()
        self.stack.setCurrentWidget(self.vocab_generator_page)

    def _on_settings_saved(self):
        """设置保存后的回调"""
        # 刷新词汇生成页面的模型状态
        self.vocab_generator_page._update_model_status()

    def _on_vocab_generated(self, vocabulary: list):
        """词汇生成完成后的回调"""
        # 刷新 Dashboard 数据
        self.dashboard.refresh_data()
        # 更新场景下拉框
        self._refresh_scene_combo()

    def _refresh_scene_combo(self):
        """刷新场景下拉框"""
        current_scene = self.scene_combo.currentText()
        self.scene_combo.clear()
        self.scene_combo.addItem("全部场景")
        for scene in self.db.get_all_scenes():
            self.scene_combo.addItem(scene)
        # 恢复选择
        index = self.scene_combo.findText(current_scene)
        if index >= 0:
            self.scene_combo.setCurrentIndex(index)

    def _on_start_from_dashboard(self, scene: str, is_reset: bool):
        """从 Dashboard 开始学习"""
        self.current_scene = scene
        index = self.scene_combo.findText(scene)
        if index >= 0:
            self.scene_combo.setCurrentIndex(index)

        self.stack.setCurrentWidget(self.learning_page)
        self._load_review_queue()
        self.card_widget.setFocus()

    def _on_scene_changed(self, scene: str):
        """场景选择改变"""
        self.current_scene = scene

    def _on_scene_selected(self, scene: str):
        """从完成页面选择场景"""
        self.current_scene = scene
        index = self.scene_combo.findText(scene)
        if index >= 0:
            self.scene_combo.setCurrentIndex(index)
        self._load_review_queue()

    def _create_stats_area(self, parent_layout):
        """创建统计区域 - 4列：今日复习 | 正确 | 错误 | 已掌握"""
        stats_frame = QFrame()
        stats_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)

        stats_layout = QHBoxLayout(stats_frame)
        stats_layout.setContentsMargins(15, 15, 15, 15)

        # 今日复习
        today_layout = QVBoxLayout()
        self.today_title = QLabel("今日复习")
        self.today_title.setStyleSheet("color: #666; font-size: 12px; border: none;")
        self.today_count = QLabel("0")
        self.today_count.setFont(QFont("Arial", 22, QFont.Bold))
        self.today_count.setStyleSheet("color: #2196F3; border: none;")
        today_layout.addWidget(self.today_title, alignment=Qt.AlignCenter)
        today_layout.addWidget(self.today_count, alignment=Qt.AlignCenter)
        stats_layout.addLayout(today_layout)

        # 分隔线
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.VLine)
        sep1.setStyleSheet("background-color: #e0e0e0;")
        stats_layout.addWidget(sep1)

        # 正确
        correct_layout = QVBoxLayout()
        self.correct_title = QLabel("正确")
        self.correct_title.setStyleSheet("color: #666; font-size: 12px; border: none;")
        self.correct_count_label = QLabel("0")
        self.correct_count_label.setFont(QFont("Arial", 22, QFont.Bold))
        self.correct_count_label.setStyleSheet("color: #4CAF50; border: none;")
        correct_layout.addWidget(self.correct_title, alignment=Qt.AlignCenter)
        correct_layout.addWidget(self.correct_count_label, alignment=Qt.AlignCenter)
        stats_layout.addLayout(correct_layout)

        # 分隔线
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.VLine)
        sep2.setStyleSheet("background-color: #e0e0e0;")
        stats_layout.addWidget(sep2)

        # 错误
        wrong_layout = QVBoxLayout()
        self.wrong_title = QLabel("错误")
        self.wrong_title.setStyleSheet("color: #666; font-size: 12px; border: none;")
        self.wrong_count_label = QLabel("0")
        self.wrong_count_label.setFont(QFont("Arial", 22, QFont.Bold))
        self.wrong_count_label.setStyleSheet("color: #f44336; border: none;")
        wrong_layout.addWidget(self.wrong_title, alignment=Qt.AlignCenter)
        wrong_layout.addWidget(self.wrong_count_label, alignment=Qt.AlignCenter)
        stats_layout.addLayout(wrong_layout)

        # 分隔线
        sep3 = QFrame()
        sep3.setFrameShape(QFrame.VLine)
        sep3.setStyleSheet("background-color: #e0e0e0;")
        stats_layout.addWidget(sep3)

        # 已掌握
        mastered_layout = QVBoxLayout()
        self.mastered_title = QLabel("已掌握")
        self.mastered_title.setStyleSheet("color: #666; font-size: 12px; border: none;")
        self.mastered_count = QLabel("0")
        self.mastered_count.setFont(QFont("Arial", 22, QFont.Bold))
        self.mastered_count.setStyleSheet("color: #FF9800; border: none;")
        mastered_layout.addWidget(self.mastered_title, alignment=Qt.AlignCenter)
        mastered_layout.addWidget(self.mastered_count, alignment=Qt.AlignCenter)
        stats_layout.addLayout(mastered_layout)

        parent_layout.addWidget(stats_frame)

    def _create_progress_area(self, parent_layout):
        """创建进度区域"""
        progress_frame = QFrame()
        progress_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)

        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(20, 15, 20, 15)

        # 进度标签
        progress_header = QHBoxLayout()
        self.progress_label = QLabel("学习进度")
        self.progress_label.setStyleSheet("color: #666; font-size: 12px; border: none;")
        self.progress_percent = QLabel("0%")
        self.progress_percent.setStyleSheet("color: #2196F3; font-size: 12px; font-weight: bold; border: none;")
        progress_header.addWidget(self.progress_label)
        progress_header.addStretch()
        progress_header.addWidget(self.progress_percent)
        progress_layout.addLayout(progress_header)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #e0e0e0;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #2196F3;
                border-radius: 4px;
            }
        """)
        progress_layout.addWidget(self.progress_bar)

        parent_layout.addWidget(progress_frame)

    def _load_review_queue(self):
        """加载复习队列"""
        self.review_queue = self.db.get_due_vocabulary(limit=20, scene=self.current_scene)
        self.wrong_queue = []
        self.current_index = 0
        self.correct_count = 0
        self.wrong_count = 0
        self.is_reinforcing = False

        self._update_stats()
        self._show_current_card()

    def _update_stats(self):
        """更新统计显示"""
        stats = self.db.get_statistics()

        # 今日需复习
        total_due = len(self.review_queue)
        if self.is_reinforcing:
            self.today_title.setText("强化学习")
            self.today_count.setText(str(len(self.wrong_queue)))
            self.today_count.setStyleSheet("color: #f44336; border: none;")
        else:
            self.today_title.setText("今日复习")
            self.today_count.setText(str(total_due))
            self.today_count.setStyleSheet("color: #2196F3; border: none;")

        # 正确数
        self.correct_count_label.setText(str(self.correct_count))

        # 错误数
        self.wrong_count_label.setText(str(self.wrong_count))

        # 已掌握
        self.mastered_count.setText(str(stats['mastered']))

        # 更新进度
        total_reviewed = self.correct_count + self.wrong_count
        if total_due > 0:
            percent = int(total_reviewed / total_due * 100)
            self.progress_bar.setMaximum(total_due)
            self.progress_bar.setValue(total_reviewed)
            self.progress_percent.setText(f"{percent}%")
        else:
            self.progress_bar.setMaximum(1)
            self.progress_bar.setValue(1)
            self.progress_percent.setText("100%")

    def _show_current_card(self):
        """显示当前卡片"""
        if self.is_reinforcing:
            # 强化学习模式
            if len(self.wrong_queue) == 0:
                # 所有错误词汇都已答对，强化学习完成
                self._show_completion("强化学习完成！")
            elif self.current_index < len(self.wrong_queue):
                vocab = self.wrong_queue[self.current_index]
                self.card_widget.set_vocabulary(vocab)
            else:
                # 到达队列末尾但还有词汇，从头循环
                self.current_index = 0
                vocab = self.wrong_queue[self.current_index]
                self.card_widget.set_vocabulary(vocab)
        else:
            # 正常复习模式
            if self.current_index < len(self.review_queue):
                vocab = self.review_queue[self.current_index]
                self.card_widget.set_vocabulary(vocab)
            else:
                # 正常复习完成，检查是否有错误词汇需要强化
                if self.wrong_queue:
                    self._start_reinforcement()
                else:
                    self._show_completion("本场景学习完成！")

    def _show_completion(self, message: str):
        """显示完成页面，带统计和推荐"""
        # 获取推荐场景（排除当前场景）
        all_scenes = self.db.get_scenes_with_due_count()
        recommended = [s for s in all_scenes if s['scene'] != self.current_scene]

        # 学习统计
        stats = {
            'correct': self.correct_count,
            'wrong': self.wrong_count
        }

        self.card_widget.show_empty_state(message, stats=stats, recommended_scenes=recommended)

    def _start_reinforcement(self):
        """开始强化学习"""
        self.is_reinforcing = True
        self.current_index = 0
        self._update_stats()
        self._show_current_card()

    def _on_review_completed(self, vocab_id: int, quality: int):
        """复习完成回调"""
        vocab = self.db.get_vocabulary_by_id(vocab_id)
        if vocab is None:
            return

        # 更新词汇状态
        updated_vocab = update_vocabulary_after_review(vocab, quality)
        self.db.update_vocabulary(updated_vocab)

        # 记录复习日志
        log = ReviewLog(
            id=None,
            vocab_id=vocab_id,
            quality=quality,
            reviewed_at=datetime.now()
        )
        self.db.add_review_log(log)

        # 统计正确/错误
        if self.is_reinforcing:
            # 强化学习模式中
            if quality >= QUALITY_GOOD:
                # 强化学习中答对了，从错误队列移除（但不从错题集移除，需用户手动移除）
                self.wrong_queue = [v for v in self.wrong_queue if v.id != vocab_id]
            # 答错了不做任何处理，词汇保留在队列中继续循环

            # 移动到下一个
            self.current_index += 1
            # 如果到达队列末尾，从头开始（如果还有错误词汇）
            if self.current_index >= len(self.wrong_queue) and len(self.wrong_queue) > 0:
                self.current_index = 0
        else:
            # 正常复习模式
            if quality >= QUALITY_GOOD:
                self.correct_count += 1
                # 答对了，不自动从错题集移除（需用户手动移除）
            else:
                self.wrong_count += 1
                # 答错了，记录到错题集
                self.db.add_wrong_answer(vocab_id)
                # 添加到强化队列（使用最新数据）
                updated_vocab = self.db.get_vocabulary_by_id(vocab_id)
                if updated_vocab and updated_vocab not in self.wrong_queue:
                    self.wrong_queue.append(updated_vocab)

            self.current_index += 1

        self._update_stats()
        self._show_current_card()

    def keyPressEvent(self, event):
        """键盘事件转发"""
        super().keyPressEvent(event)

    def closeEvent(self, event):
        """关闭窗口事件"""
        event.accept()

    # ==================== 对话训练 ====================

    def _on_start_conversation(self, scene: str):
        """开始对话训练"""
        conversations = self.db.get_conversations_by_scene(scene)
        if conversations:
            self.conversation_page.set_conversation(conversations[0])
            self.stack.setCurrentWidget(self.conversation_page)
        else:
            QMessageBox.information(self, "提示", "暂无可用的对话训练数据")

    def _on_start_wrong_review(self):
        """开始错题复习"""
        wrong_list = self.db.get_wrong_answers(include_resolved=False)
        if not wrong_list:
            QMessageBox.information(self, "提示", "错题集为空，继续保持！")
            return

        # 设置为错题复习模式
        self.review_queue = wrong_list
        self.wrong_queue = []
        self.current_index = 0
        self.correct_count = 0
        self.wrong_count = 0
        self.is_reinforcing = False
        self.current_scene = "错题复习"

        # 更新场景选择
        index = self.scene_combo.findText("全部场景")
        if index >= 0:
            self.scene_combo.setCurrentIndex(index)

        self.stack.setCurrentWidget(self.learning_page)
        self._update_stats()
        self._show_current_card()
        self.card_widget.setFocus()

    def _on_conversation_completed(self, conv_id: int, score: int, mode: str):
        """对话训练完成"""
        # 保存进度
        self.db.save_conversation_progress(conv_id, mode, score)

        # 检查是否有下一个对话
        conv = self.db.get_conversation_by_id(conv_id)
        if conv:
            conversations = self.db.get_conversations_by_scene(conv.scene)
            # 找到当前对话的索引
            current_idx = -1
            for i, c in enumerate(conversations):
                if c.id == conv_id:
                    current_idx = i
                    break

            # 如果有下一个对话
            if current_idx >= 0 and current_idx + 1 < len(conversations):
                next_conv = conversations[current_idx + 1]
                reply = QMessageBox.question(
                    self, '继续训练',
                    f'对话训练完成！得分：{score}分\n\n是否继续下一组对话「{next_conv.title}」？',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes
                )
                if reply == QMessageBox.Yes:
                    self.conversation_page.set_conversation(next_conv)
                    return

        # 返回 Dashboard
        QMessageBox.information(self, "完成", f"对话训练完成！得分：{score}分")
        self._show_dashboard()
