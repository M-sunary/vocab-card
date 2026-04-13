"""
Dashboard 面板 - 学习情况汇总
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QGridLayout, QMessageBox, QScrollArea, QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont


class DashboardWidget(QWidget):
    """Dashboard 面板"""

    start_learning = pyqtSignal(str, bool)  # (scene, is_reset)
    start_conversation = pyqtSignal(str)    # scene
    start_wrong_review = pyqtSignal()       # 开始错题复习
    open_settings = pyqtSignal()            # 打开设置
    open_vocab_generator = pyqtSignal()     # 打开词汇生成

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.show_resolved = False  # 是否显示已解决的错题
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #f5f5f5;
            }
        """)

        # 内容容器
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(15)

        # 标题栏
        header_layout = QHBoxLayout()

        title = QLabel("📊 学习概览")
        title.setFont(QFont("PingFang SC", 22, QFont.Bold))
        header_layout.addWidget(title)

        header_layout.addStretch()

        # 设置按钮
        settings_btn = QPushButton("⚙️ 设置")
        settings_btn.setFixedHeight(32)
        settings_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 0 12px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #eee; }
        """)
        settings_btn.clicked.connect(lambda: self.open_settings.emit())
        header_layout.addWidget(settings_btn)

        layout.addLayout(header_layout)

        # 统计卡片区域
        self._create_stats_cards(layout)

        # 操作按钮区域（移到上面）
        self._create_action_buttons(layout)

        # 场景进度区域
        self._create_scene_progress(layout)

        # 错题集区域
        self._create_wrong_answers_section(layout)

        layout.addStretch()

        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)

    def _create_stats_cards(self, parent_layout):
        """创建统计卡片"""
        cards_frame = QFrame()
        cards_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
            }
        """)

        grid = QGridLayout(cards_frame)
        grid.setContentsMargins(15, 15, 15, 15)
        grid.setSpacing(10)

        # 统计数据
        self.stat_labels = {}
        stats_config = [
            ('total', '总词汇', '#2196F3', 0, 0),
            ('mastered', '已掌握', '#4CAF50', 0, 1),
            ('learning', '学习中', '#FF9800', 0, 2),
            ('new', '未学习', '#9E9E9E', 0, 3),
            ('due_today', '今日待复习', '#f44336', 1, 0),
            ('reviewed_today', '今日已复习', '#8BC34A', 1, 1),
        ]

        for key, label, color, row, col in stats_config:
            card = self._create_stat_card(label, "0", color)
            self.stat_labels[key] = card['value_label']
            grid.addWidget(card['widget'], row, col)

        parent_layout.addWidget(cards_frame)

    def _create_stat_card(self, title, value, color):
        """创建单个统计卡片"""
        widget = QFrame()
        widget.setStyleSheet(f"""
            QFrame {{
                background-color: #fafafa;
                border: none;
                border-radius: 6px;
                border-left: 3px solid {color};
            }}
        """)
        widget.setFixedHeight(65)

        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #666; font-size: 11px; border: none;")

        value_label = QLabel(value)
        value_label.setFont(QFont("Arial", 20, QFont.Bold))
        value_label.setStyleSheet(f"color: {color}; border: none;")

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        return {'widget': widget, 'value_label': value_label}

    def _create_action_buttons(self, parent_layout):
        """创建操作按钮"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(10)

        header = QLabel("🎯 开始学习")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #333; border: none;")
        layout.addWidget(header)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        # 继续复习按钮
        self.continue_btn = QPushButton("📖 继续今日复习")
        self.continue_btn.setFixedHeight(42)
        self.continue_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #1976D2; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.continue_btn.clicked.connect(lambda: self.start_learning.emit("全部场景", False))
        btn_layout.addWidget(self.continue_btn)

        # 对话训练按钮
        self.conversation_btn = QPushButton("💬 对话训练")
        self.conversation_btn.setFixedHeight(42)
        self.conversation_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #7B1FA2; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.conversation_btn.clicked.connect(lambda: self.start_conversation.emit("全部场景"))
        btn_layout.addWidget(self.conversation_btn)

        # 重新学习按钮
        reset_btn = QPushButton("🔄 重置")
        reset_btn.setFixedHeight(42)
        reset_btn.setFixedWidth(80)
        reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #F57C00; }
        """)
        reset_btn.clicked.connect(self._on_reset_all)
        btn_layout.addWidget(reset_btn)

        layout.addLayout(btn_layout)

        # 第二行按钮：词汇生成
        btn_layout2 = QHBoxLayout()
        btn_layout2.setSpacing(10)

        # AI 词汇生成按钮
        vocab_gen_btn = QPushButton("🤖 AI 词汇生成")
        vocab_gen_btn.setFixedHeight(42)
        vocab_gen_btn.setStyleSheet("""
            QPushButton {
                background-color: #00BCD4;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #00ACC1; }
        """)
        vocab_gen_btn.clicked.connect(lambda: self.open_vocab_generator.emit())
        btn_layout2.addWidget(vocab_gen_btn)

        layout.addLayout(btn_layout2)
        parent_layout.addWidget(frame)

    def _create_scene_progress(self, parent_layout):
        """创建场景进度区域"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(5)

        header = QLabel("📚 各场景学习进度")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #333; border: none;")
        layout.addWidget(header)

        self.scene_container = QVBoxLayout()
        self.scene_container.setSpacing(3)
        layout.addLayout(self.scene_container)

        parent_layout.addWidget(frame)

    def _create_wrong_answers_section(self, parent_layout):
        """创建错题集区域"""
        self.wrong_frame = QFrame()
        self.wrong_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(self.wrong_frame)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(8)

        # 标题行
        header_layout = QHBoxLayout()
        self.wrong_header = QLabel("📝 错题集 (0)")
        self.wrong_header.setStyleSheet("font-size: 13px; font-weight: bold; color: #f44336; border: none;")
        header_layout.addWidget(self.wrong_header)

        # 显示已解决的错题
        self.show_resolved_cb = QCheckBox("显示历史")
        self.show_resolved_cb.setStyleSheet("color: #666; font-size: 11px;")
        self.show_resolved_cb.toggled.connect(self._on_show_resolved_changed)
        header_layout.addWidget(self.show_resolved_cb)

        header_layout.addStretch()

        # 复习错题按钮
        self.wrong_review_btn = QPushButton("复习错题")
        self.wrong_review_btn.setFixedHeight(26)
        self.wrong_review_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 0 12px;
                font-size: 11px;
            }
            QPushButton:hover { background-color: #d32f2f; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.wrong_review_btn.clicked.connect(lambda: self.start_wrong_review.emit())
        header_layout.addWidget(self.wrong_review_btn)

        layout.addLayout(header_layout)

        # 错题列表容器
        self.wrong_container = QVBoxLayout()
        self.wrong_container.setContentsMargins(0, 0, 0, 0)
        self.wrong_container.setSpacing(3)
        layout.addLayout(self.wrong_container)

        # 空状态提示
        self.wrong_empty_label = QLabel("暂无错题，继续保持！")
        self.wrong_empty_label.setAlignment(Qt.AlignCenter)
        self.wrong_empty_label.setStyleSheet("color: #4CAF50; font-size: 12px; padding: 10px;")
        layout.addWidget(self.wrong_empty_label)

        parent_layout.addWidget(self.wrong_frame)

    def _on_show_resolved_changed(self, checked):
        """显示/隐藏已解决错题"""
        self.show_resolved = checked
        self._update_wrong_answers()

    def _on_reset_all(self):
        """重新学习全部"""
        reply = QMessageBox.question(
            self, '确认重置',
            '确定要重置所有学习进度吗？\n所有词汇将重新开始学习。',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._reset_all_vocabulary()
            self.start_learning.emit("全部场景", True)

    def _reset_all_vocabulary(self):
        """重置所有词汇"""
        from datetime import date
        import sqlite3

        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        today = date.today().isoformat()

        cursor.execute('''
            UPDATE vocabulary
            SET status = 'new',
                next_review = ?,
                ease_factor = 2.5,
                interval = 0,
                repetitions = 0
        ''', (today,))

        # 同时清空错题集
        cursor.execute('DELETE FROM wrong_answers')

        conn.commit()
        conn.close()

    def refresh_data(self):
        """刷新数据显示"""
        stats = self.db.get_statistics()

        # 更新统计卡片
        self.stat_labels['total'].setText(str(stats['total']))
        self.stat_labels['mastered'].setText(str(stats['mastered']))
        self.stat_labels['learning'].setText(str(stats['learning']))
        self.stat_labels['new'].setText(str(stats['new']))
        self.stat_labels['due_today'].setText(str(stats['due_today']))
        self.stat_labels['reviewed_today'].setText(str(stats['reviewed_today']))

        # 更新继续按钮状态
        due_count = len(self.db.get_due_vocabulary(limit=100))
        if due_count > 0:
            self.continue_btn.setEnabled(True)
            self.continue_btn.setText(f"📖 继续复习 ({due_count})")
        else:
            self.continue_btn.setEnabled(False)
            self.continue_btn.setText("📖 今日已完成")

        # 更新对话训练按钮状态
        conv_count = self.db.get_conversation_count()
        if conv_count > 0:
            self.conversation_btn.setEnabled(True)
            self.conversation_btn.setText(f"💬 对话训练 ({conv_count})")
        else:
            self.conversation_btn.setEnabled(False)
            self.conversation_btn.setText("💬 对话训练")

        # 更新场景进度
        self._update_scene_progress()

        # 更新错题集
        self._update_wrong_answers()

    def _update_scene_progress(self):
        """更新场景进度"""
        # 清除旧内容
        while self.scene_container.count():
            item = self.scene_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # 获取场景统计
        scenes = self.db.get_all_scenes()
        scene_stats = self._get_scene_stats()

        for scene in scenes:
            if scene in scene_stats:
                stat = scene_stats[scene]
                row = self._create_scene_row(scene, stat['mastered'], stat['learning'], stat['total'])
                self.scene_container.addWidget(row)

    def _get_scene_stats(self):
        """获取各场景统计"""
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT scene,
                   COUNT(*) as total,
                   SUM(CASE WHEN status = 'mastered' THEN 1 ELSE 0 END) as mastered,
                   SUM(CASE WHEN status = 'learning' THEN 1 ELSE 0 END) as learning
            FROM vocabulary
            WHERE scene IS NOT NULL
            GROUP BY scene
        ''')

        stats = {}
        for row in cursor.fetchall():
            stats[row[0]] = {'total': row[1], 'mastered': row[2], 'learning': row[3]}

        conn.close()
        return stats

    def _create_scene_row(self, scene, mastered, learning, total):
        """创建场景进度行"""
        widget = QWidget()
        widget.setMinimumHeight(28)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(10)

        # 场景名称
        name_label = QLabel(scene)
        name_label.setMinimumWidth(90)
        name_label.setStyleSheet("color: #333; font-size: 12px;")
        layout.addWidget(name_label)

        # 进度条背景
        progress_bg = QFrame()
        progress_bg.setFixedHeight(8)
        progress_bg.setFixedWidth(150)
        progress_bg.setStyleSheet("""
            QFrame {
                background-color: #e0e0e0;
                border-radius: 4px;
            }
        """)

        # 学习中进度条（橙色，包含 learning + mastered）
        learned = mastered + learning
        learned_percent = (learned / total * 100) if total > 0 else 0
        learning_bar = QFrame(progress_bg)
        learning_bar.setFixedHeight(8)
        learning_bar.setFixedWidth(max(0, int(150 * learned_percent / 100)))
        learning_bar.setStyleSheet("""
            QFrame {
                background-color: #FF9800;
                border-radius: 4px;
            }
        """)
        learning_bar.move(0, 0)

        # 已掌握进度条（绿色，覆盖在橙色上面）
        mastered_percent = (mastered / total * 100) if total > 0 else 0
        mastered_bar = QFrame(progress_bg)
        mastered_bar.setFixedHeight(8)
        mastered_bar.setFixedWidth(max(0, int(150 * mastered_percent / 100)))
        mastered_bar.setStyleSheet("""
            QFrame {
                background-color: #4CAF50;
                border-radius: 4px;
            }
        """)
        mastered_bar.move(0, 0)

        layout.addWidget(progress_bg)

        # 数字：已学习/总数
        count_label = QLabel(f"{learned}/{total}")
        count_label.setStyleSheet("color: #666; font-size: 12px;")
        count_label.setFixedWidth(50)
        layout.addWidget(count_label)

        layout.addStretch()

        return widget

    def _update_wrong_answers(self):
        """更新错题集显示"""
        # 清除旧内容
        while self.wrong_container.count():
            item = self.wrong_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # 获取错题
        wrong_list = self.db.get_wrong_answers(include_resolved=self.show_resolved)
        unresolved_count = self.db.get_wrong_answer_count()

        # 更新标题
        if self.show_resolved:
            self.wrong_header.setText(f"📝 错题集 ({len(wrong_list)})")
        else:
            self.wrong_header.setText(f"📝 错题集 ({unresolved_count})")

        # 更新按钮状态
        self.wrong_review_btn.setEnabled(unresolved_count > 0)

        if len(wrong_list) == 0:
            self.wrong_empty_label.show()
            if self.show_resolved:
                self.wrong_empty_label.setText("暂无错题记录")
            else:
                self.wrong_empty_label.setText("暂无错题，继续保持！✓")
        else:
            self.wrong_empty_label.hide()
            # 显示错题
            for vocab in wrong_list[:15]:
                row = self._create_wrong_row(vocab)
                self.wrong_container.addWidget(row)

            if len(wrong_list) > 15:
                more_label = QLabel(f"... 还有 {len(wrong_list) - 15} 个")
                more_label.setAlignment(Qt.AlignCenter)
                more_label.setStyleSheet("color: #999; font-size: 10px;")
                self.wrong_container.addWidget(more_label)

    def _create_wrong_row(self, vocab):
        """创建错题行"""
        widget = QWidget()
        widget.setMinimumHeight(26)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(5, 3, 5, 3)
        layout.setSpacing(8)

        # 状态标记
        is_resolved = getattr(vocab, 'is_resolved', 0)
        if is_resolved:
            status_label = QLabel("✓")
            status_label.setStyleSheet("color: #4CAF50; font-size: 12px;")
        else:
            status_label = QLabel(f"×{getattr(vocab, 'wrong_count', 1)}")
            status_label.setStyleSheet("color: #f44336; font-size: 12px; font-weight: bold;")
        status_label.setFixedWidth(28)
        layout.addWidget(status_label)

        # 单词
        word_label = QLabel(vocab.word)
        word_label.setMinimumWidth(100)
        word_label.setStyleSheet("color: #333; font-size: 12px; font-weight: bold;")
        layout.addWidget(word_label)

        # 含义
        meaning_label = QLabel(vocab.meaning)
        meaning_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(meaning_label)

        layout.addStretch()

        # 场景标签
        scene_label = QLabel(vocab.scene or "")
        scene_label.setStyleSheet("""
            color: #888;
            background-color: #f0f0f0;
            border-radius: 3px;
            padding: 2px 6px;
            font-size: 10px;
        """)
        layout.addWidget(scene_label)

        # 删除按钮（只显示未解决的错题）
        if not is_resolved:
            remove_btn = QPushButton("✕")
            remove_btn.setFixedSize(20, 20)
            remove_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #999;
                    border: none;
                    font-size: 12px;
                }
                QPushButton:hover {
                    color: #f44336;
                    background-color: #ffebee;
                    border-radius: 10px;
                }
            """)
            remove_btn.setToolTip("从错题集移除")
            remove_btn.clicked.connect(lambda checked, vid=vocab.id: self._remove_wrong_answer(vid))
            layout.addWidget(remove_btn)

        return widget

    def _remove_wrong_answer(self, vocab_id: int):
        """从错题集移除"""
        self.db.resolve_wrong_answer(vocab_id)
        self._update_wrong_answers()
