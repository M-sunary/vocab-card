"""
词汇生成页面

支持通过 AI 自动生成新场景词汇
"""
import json
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QComboBox, QScrollArea, QMessageBox,
    QGroupBox, QFormLayout, QSpinBox, QTextEdit, QProgressBar,
    QListWidget, QListWidgetItem, QSplitter, QStyleFactory
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QFont

from config import ConfigManager, MODEL_PROVIDERS


class GenerateWorker(QThread):
    """词汇生成工作线程"""

    progress = pyqtSignal(str)  # 进度消息
    finished = pyqtSignal(list)  # 生成完成
    error = pyqtSignal(str)  # 错误消息

    def __init__(self, provider: str, model: str, api_key: str, base_url: str,
                 scene: str, count: int, difficulty: str, week: int):
        super().__init__()
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.scene = scene
        self.count = count
        self.difficulty = difficulty
        self.week = week

    def run(self):
        try:
            self.progress.emit("正在连接 AI 服务...")

            if self.provider == "anthropic":
                vocabulary = self._generate_with_anthropic()
            else:
                vocabulary = self._generate_with_openai_compatible()

            self.finished.emit(vocabulary)

        except Exception as e:
            self.error.emit(str(e))

    def _get_prompt(self) -> str:
        """生成提示词"""
        difficulty_desc = {
            "beginner": "A1-A2级别，日常基础词汇",
            "intermediate": "B1-B2级别，实用场景词汇",
            "advanced": "C1级别，专业深度词汇"
        }

        return f"""请为英语学习者生成 {self.count} 个与「{self.scene}」场景相关的实用英语词汇/短语。

要求:
1. 难度级别: {difficulty_desc.get(self.difficulty, difficulty_desc['intermediate'])}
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
    "scene": "{self.scene}",
    "week": {self.week}
  }}
]

注意:
- 只返回 JSON 数组，不要有其他文字
- 确保 JSON 格式正确，可以被直接解析
- 音标要准确，使用标准 IPA 符号"""

    def _generate_with_anthropic(self) -> list:
        """使用 Anthropic API 生成"""
        try:
            import anthropic
        except ImportError:
            raise Exception("请先安装 anthropic 库: pip install anthropic")

        self.progress.emit("正在生成词汇...")

        client = anthropic.Anthropic(api_key=self.api_key)

        message = client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": self._get_prompt()}]
        )

        return self._parse_response(message.content[0].text)

    def _generate_with_openai_compatible(self) -> list:
        """使用 OpenAI 兼容 API 生成"""
        try:
            import openai
        except ImportError:
            raise Exception("请先安装 openai 库: pip install openai")

        self.progress.emit("正在生成词汇...")

        client = openai.OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": self._get_prompt()}],
            max_tokens=4096
        )

        return self._parse_response(response.choices[0].message.content)

    def _parse_response(self, response_text: str) -> list:
        """解析响应"""
        self.progress.emit("正在解析结果...")

        text = response_text.strip()

        # 处理可能的 markdown 代码块
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])

        vocabulary = json.loads(text)

        # 验证格式
        required_fields = ['word', 'phonetic', 'meaning', 'example', 'scene', 'week']
        for item in vocabulary:
            for field in required_fields:
                if field not in item:
                    raise Exception(f"词汇 '{item.get('word', 'unknown')}' 缺少字段 '{field}'")

        return vocabulary


class VocabGeneratorWidget(QWidget):
    """词汇生成页面"""

    back_requested = pyqtSignal()
    vocab_generated = pyqtSignal(list)  # 生成完成信号

    # 推荐的新场景
    SUGGESTED_SCENES = [
        "银行与金融",
        "健身与运动",
        "美容美发",
        "租房与房产",
        "汽车与驾驶",
        "快递与物流",
        "网络与科技",
        "教育与学习",
        "法律与权益",
        "宠物与养护",
    ]

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.config = ConfigManager()
        self.generated_vocabulary = []
        self.worker = None
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 顶部导航
        nav_frame = QFrame()
        nav_frame.setFixedHeight(50)
        nav_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border-bottom: 1px solid #e0e0e0;
            }
        """)
        nav_layout = QHBoxLayout(nav_frame)
        nav_layout.setContentsMargins(15, 0, 15, 0)

        back_btn = QPushButton("← 返回")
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
            QPushButton:hover { background-color: #eee; }
        """)
        back_btn.clicked.connect(lambda: self.back_requested.emit())
        nav_layout.addWidget(back_btn)

        title = QLabel("🤖 AI 词汇生成")
        title.setFont(QFont("PingFang SC", 18, QFont.Bold))
        nav_layout.addWidget(title)
        nav_layout.addStretch()

        # 当前模型状态
        self.model_status = QLabel()
        self.model_status.setStyleSheet("color: #666; font-size: 12px;")
        nav_layout.addWidget(self.model_status)

        main_layout.addWidget(nav_frame)

        # 主内容区域 - 使用分割器
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #e0e0e0;
                width: 1px;
            }
        """)

        # 左侧：生成配置
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)

        # 右侧：预览和操作
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)

        splitter.setSizes([350, 450])
        main_layout.addWidget(splitter)

        # 更新模型状态
        self._update_model_status()

    def _create_left_panel(self) -> QWidget:
        """创建左侧配置面板"""
        panel = QWidget()
        panel.setStyleSheet("background-color: #f5f5f5;")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 10, 15, 15)
        layout.setSpacing(12)

        # 场景选择
        scene_group = QGroupBox("场景配置")
        scene_group.setStyleSheet("""
            QGroupBox {
                font-size: 13px;
                font-weight: bold;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: white;
                margin-top: 5px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLabel {
                color: #555;
                font-size: 13px;
                font-weight: normal;
            }
            QComboBox {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 6px 10px;
                background-color: white;
                font-size: 13px;
                color: #333;
            }
            QComboBox:hover {
                border-color: #9C27B0;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #ddd;
                background-color: white;
                selection-background-color: #f0e6f6;
                selection-color: #9C27B0;
            }
            QSpinBox {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 6px 10px;
                background-color: white;
                font-size: 13px;
                color: #333;
            }
            QSpinBox:hover {
                border-color: #9C27B0;
            }
        """)
        scene_layout = QFormLayout(scene_group)
        scene_layout.setContentsMargins(15, 20, 15, 15)
        scene_layout.setSpacing(10)

        # 场景名称
        self.scene_input = QComboBox()
        self.scene_input.setStyle(QStyleFactory.create('Fusion'))
        self.scene_input.setEditable(True)
        self.scene_input.setFixedHeight(36)
        self.scene_input.addItem("-- 输入或选择场景 --")
        for scene in self.SUGGESTED_SCENES:
            self.scene_input.addItem(scene)
        self.scene_input.setCurrentIndex(0)
        scene_layout.addRow("场景名称:", self.scene_input)

        # 词汇数量
        self.count_spin = QSpinBox()
        self.count_spin.setStyle(QStyleFactory.create('Fusion'))
        self.count_spin.setRange(5, 30)
        self.count_spin.setValue(self.config.get_generation_settings().get("default_count", 10))
        self.count_spin.setFixedHeight(36)
        scene_layout.addRow("词汇数量:", self.count_spin)

        # 难度级别
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.setStyle(QStyleFactory.create('Fusion'))
        self.difficulty_combo.addItem("初级 (A1-A2)", "beginner")
        self.difficulty_combo.addItem("中级 (B1-B2)", "intermediate")
        self.difficulty_combo.addItem("高级 (C1)", "advanced")
        self.difficulty_combo.setFixedHeight(36)
        self.difficulty_combo.setCurrentIndex(1)
        scene_layout.addRow("难度级别:", self.difficulty_combo)

        # 学习周次
        self.week_spin = QSpinBox()
        self.week_spin.setStyle(QStyleFactory.create('Fusion'))
        self.week_spin.setRange(1, 52)
        self.week_spin.setValue(self._get_next_week())
        self.week_spin.setFixedHeight(36)
        scene_layout.addRow("学习周次:", self.week_spin)

        layout.addWidget(scene_group)

        # 生成按钮
        self.generate_btn = QPushButton("🚀 生成词汇")
        self.generate_btn.setFixedHeight(50)
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #7B1FA2; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.generate_btn.clicked.connect(self._start_generation)
        layout.addWidget(self.generate_btn)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setRange(0, 0)  # 不确定进度
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                background-color: #e0e0e0;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background-color: #9C27B0;
                border-radius: 2px;
            }
        """)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        # 状态标签
        self.status_label = QLabel()
        self.status_label.setStyleSheet("color: #666; font-size: 12px;")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        # 现有场景统计
        stats_group = QGroupBox("现有场景")
        stats_group.setStyleSheet("""
            QGroupBox {
                font-size: 13px;
                font-weight: bold;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: white;
                margin-top: 5px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        stats_layout = QVBoxLayout(stats_group)
        stats_layout.setContentsMargins(10, 15, 10, 10)

        self.scene_list = QListWidget()
        self.scene_list.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: transparent;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #f0f0f0;
            }
        """)
        self.scene_list.setMaximumHeight(200)
        stats_layout.addWidget(self.scene_list)

        layout.addWidget(stats_group)
        layout.addStretch()

        return panel

    def _create_right_panel(self) -> QWidget:
        """创建右侧预览面板"""
        panel = QWidget()
        panel.setStyleSheet("background-color: white;")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 10, 15, 15)
        layout.setSpacing(12)

        # 预览标题
        header_layout = QHBoxLayout()
        preview_title = QLabel("📝 生成预览")
        preview_title.setFont(QFont("PingFang SC", 14, QFont.Bold))
        header_layout.addWidget(preview_title)

        self.preview_count = QLabel("(0 个词汇)")
        self.preview_count.setStyleSheet("color: #666; font-size: 12px;")
        header_layout.addWidget(self.preview_count)
        header_layout.addStretch()

        # 清空按钮
        clear_btn = QPushButton("清空")
        clear_btn.setFixedHeight(30)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 0 12px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #eee; }
        """)
        clear_btn.clicked.connect(self._clear_preview)
        header_layout.addWidget(clear_btn)

        layout.addLayout(header_layout)

        # 预览区域
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #e0e0e0;
                border-radius: 6px;
                padding: 10px;
                font-size: 13px;
                line-height: 1.6;
            }
        """)
        self.preview_text.setPlaceholderText("生成的词汇将显示在这里...")
        layout.addWidget(self.preview_text)

        # 底部操作按钮
        btn_layout = QHBoxLayout()

        self.save_btn = QPushButton("💾 保存到 JSON")
        self.save_btn.setFixedHeight(40)
        self.save_btn.setEnabled(False)
        self.save_btn.setStyleSheet("""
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
        self.save_btn.clicked.connect(self._save_vocabulary)
        btn_layout.addWidget(self.save_btn)

        self.import_btn = QPushButton("📥 导入到数据库")
        self.import_btn.setFixedHeight(40)
        self.import_btn.setEnabled(False)
        self.import_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #43A047; }
            QPushButton:disabled { background-color: #ccc; }
        """)
        self.import_btn.clicked.connect(self._import_to_database)
        btn_layout.addWidget(self.import_btn)

        layout.addLayout(btn_layout)

        return panel

    def _get_next_week(self) -> int:
        """获取下一个周次"""
        try:
            vocab_list = self.db.get_all_vocabulary()
            max_week = max([v.week for v in vocab_list if v.week], default=12)
            return max_week + 1
        except:
            return 13

    def _update_model_status(self):
        """更新模型状态显示"""
        provider = self.config.get_active_provider()
        model = self.config.get_active_model()
        provider_name = MODEL_PROVIDERS.get(provider, {}).get("name", provider)

        if self.config.is_provider_configured(provider):
            self.model_status.setText(f"✅ {provider_name}")
            self.model_status.setStyleSheet("color: #4CAF50; font-size: 12px;")
            self.generate_btn.setEnabled(True)
        else:
            self.model_status.setText(f"⚠️ {provider_name} 未配置")
            self.model_status.setStyleSheet("color: #FF9800; font-size: 12px;")
            self.generate_btn.setEnabled(False)

    def refresh_data(self):
        """刷新数据"""
        self._update_model_status()
        self._update_scene_list()

    def _update_scene_list(self):
        """更新场景列表"""
        self.scene_list.clear()

        scenes = self.db.get_all_scenes()
        scene_stats = self._get_scene_stats()

        for scene in scenes:
            count = scene_stats.get(scene, 0)
            item = QListWidgetItem(f"{scene} ({count})")
            self.scene_list.addItem(item)

        # 总计
        total = sum(scene_stats.values())
        item = QListWidgetItem(f"─────────────")
        item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
        self.scene_list.addItem(item)
        item = QListWidgetItem(f"总计: {total} 个词汇")
        item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
        self.scene_list.addItem(item)

    def _get_scene_stats(self) -> dict:
        """获取场景统计"""
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT scene, COUNT(*) as count
            FROM vocabulary
            WHERE scene IS NOT NULL
            GROUP BY scene
        ''')

        stats = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return stats

    def _start_generation(self):
        """开始生成"""
        # 验证场景
        scene = self.scene_input.currentText().strip()
        if not scene or scene == "-- 输入或选择场景 --":
            QMessageBox.warning(self, "提示", "请输入或选择场景名称")
            return

        # 获取配置
        provider = self.config.get_active_provider()
        model = self.config.get_active_model()
        api_key = self.config.get_api_key(provider)
        base_url = self.config.get_base_url(provider)

        if not api_key:
            QMessageBox.warning(self, "提示", f"请先配置 {MODEL_PROVIDERS[provider]['name']} 的 API Key")
            return

        # 禁用按钮，显示进度
        self.generate_btn.setEnabled(False)
        self.progress_bar.show()
        self.status_label.setText("正在生成...")

        # 创建工作线程
        self.worker = GenerateWorker(
            provider=provider,
            model=model,
            api_key=api_key,
            base_url=base_url,
            scene=scene,
            count=self.count_spin.value(),
            difficulty=self.difficulty_combo.currentData(),
            week=self.week_spin.value()
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_progress(self, message: str):
        """进度更新"""
        self.status_label.setText(message)

    def _on_finished(self, vocabulary: list):
        """生成完成"""
        self.progress_bar.hide()
        self.generate_btn.setEnabled(True)
        self.status_label.setText(f"✅ 生成完成: {len(vocabulary)} 个词汇")

        self.generated_vocabulary = vocabulary
        self._show_preview(vocabulary)

        self.save_btn.setEnabled(True)
        self.import_btn.setEnabled(True)

    def _on_error(self, error_msg: str):
        """生成错误"""
        self.progress_bar.hide()
        self.generate_btn.setEnabled(True)
        self.status_label.setText(f"❌ 生成失败")

        QMessageBox.critical(self, "生成失败", f"错误: {error_msg}")

    def _show_preview(self, vocabulary: list):
        """显示预览"""
        self.preview_count.setText(f"({len(vocabulary)} 个词汇)")

        preview_html = ""
        for i, item in enumerate(vocabulary, 1):
            preview_html += f"""
<div style="margin-bottom: 15px; padding: 10px; background-color: #f9f9f9; border-radius: 6px;">
    <div style="font-weight: bold; color: #333; font-size: 14px;">
        {i}. {item['word']}
        <span style="color: #666; font-weight: normal; font-size: 12px;">{item['phonetic']}</span>
    </div>
    <div style="color: #2196F3; margin: 5px 0;">{item['meaning']}</div>
    <div style="color: #666; font-style: italic; font-size: 12px;">"{item['example']}"</div>
</div>
"""
        self.preview_text.setHtml(preview_html)

    def _clear_preview(self):
        """清空预览"""
        self.generated_vocabulary = []
        self.preview_text.clear()
        self.preview_count.setText("(0 个词汇)")
        self.save_btn.setEnabled(False)
        self.import_btn.setEnabled(False)
        self.status_label.clear()

    def _save_vocabulary(self):
        """保存到 JSON 文件"""
        if not self.generated_vocabulary:
            return

        import os
        from datetime import datetime

        # 创建目录
        generated_dir = os.path.join(os.path.dirname(__file__), 'data', 'generated')
        os.makedirs(generated_dir, exist_ok=True)

        # 生成文件名
        scene = self.generated_vocabulary[0].get('scene', 'unknown')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{scene}_{timestamp}.json"
        filepath = os.path.join(generated_dir, filename)

        # 保存
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.generated_vocabulary, f, ensure_ascii=False, indent=2)

        QMessageBox.information(self, "保存成功", f"词汇已保存到:\n{filepath}")

    def _import_to_database(self):
        """导入到数据库"""
        if not self.generated_vocabulary:
            return

        # 确认导入
        reply = QMessageBox.question(
            self, '确认导入',
            f'确定要将 {len(self.generated_vocabulary)} 个词汇导入到数据库吗？',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )

        if reply != QMessageBox.Yes:
            return

        # 导入
        from models import Vocabulary
        count = 0
        for item in self.generated_vocabulary:
            vocab = Vocabulary.from_dict(item)
            # 检查是否已存在
            import sqlite3
            with sqlite3.connect(self.db.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT id FROM vocabulary WHERE word = ? AND meaning = ?',
                    (vocab.word, vocab.meaning)
                )
                if cursor.fetchone() is None:
                    self.db.add_vocabulary(vocab)
                    count += 1

        QMessageBox.information(
            self, "导入完成",
            f"成功导入 {count} 个词汇\n跳过 {len(self.generated_vocabulary) - count} 个重复词汇"
        )

        # 刷新场景列表
        self._update_scene_list()

        # 发送信号
        self.vocab_generated.emit(self.generated_vocabulary)
