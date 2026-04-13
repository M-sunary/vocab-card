"""
设置页面 - API 配置
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QComboBox, QScrollArea, QMessageBox,
    QGroupBox, QFormLayout, QCheckBox, QSpinBox, QStyleFactory
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from config import ConfigManager, MODEL_PROVIDERS


class SettingsWidget(QWidget):
    """设置页面"""

    settings_saved = pyqtSignal()
    back_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = ConfigManager()
        self.api_key_inputs = {}
        self.base_url_inputs = {}
        self._init_ui()
        self._load_settings()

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

        title = QLabel("⚙️ 设置")
        title.setFont(QFont("PingFang SC", 18, QFont.Bold))
        nav_layout.addWidget(title)
        nav_layout.addStretch()

        save_btn = QPushButton("保存设置")
        save_btn.setFixedHeight(36)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 0 20px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #43A047; }
        """)
        save_btn.clicked.connect(self._save_settings)
        nav_layout.addWidget(save_btn)

        main_layout.addWidget(nav_frame)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #f5f5f5;
            }
        """)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(25, 20, 25, 20)
        content_layout.setSpacing(20)

        # 当前模型选择
        self._create_model_selection(content_layout)

        # API 配置区域
        self._create_api_config(content_layout)

        # 生成设置
        self._create_generation_settings(content_layout)

        content_layout.addStretch()
        scroll.setWidget(content)
        main_layout.addWidget(scroll)

    def _create_model_selection(self, parent_layout):
        """创建模型选择区域"""
        group = QGroupBox("当前使用的模型")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: white;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
            QLabel {
                color: #555;
                font-size: 13px;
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
                border-color: #4CAF50;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #ddd;
                background-color: white;
                selection-background-color: #e8f5e9;
                selection-color: #4CAF50;
            }
        """)

        layout = QFormLayout(group)
        layout.setContentsMargins(15, 20, 15, 15)
        layout.setSpacing(12)

        # 提供商选择
        self.provider_combo = QComboBox()
        self.provider_combo.setStyle(QStyleFactory.create('Fusion'))
        self.provider_combo.setFixedHeight(36)
        self.provider_combo.setMinimumWidth(250)
        for provider_id, provider_info in MODEL_PROVIDERS.items():
            self.provider_combo.addItem(provider_info["name"], provider_id)
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        layout.addRow("AI 提供商:", self.provider_combo)

        # 模型选择
        self.model_combo = QComboBox()
        self.model_combo.setStyle(QStyleFactory.create('Fusion'))
        self.model_combo.setFixedHeight(36)
        self.model_combo.setMinimumWidth(250)
        layout.addRow("模型:", self.model_combo)

        # 状态提示
        self.status_label = QLabel()
        self.status_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addRow("", self.status_label)

        parent_layout.addWidget(group)

    def _create_api_config(self, parent_layout):
        """创建 API 配置区域"""
        group = QGroupBox("API 密钥配置")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: white;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)

        layout = QVBoxLayout(group)
        layout.setContentsMargins(15, 20, 15, 15)
        layout.setSpacing(15)

        # 为每个提供商创建配置项
        for provider_id, provider_info in MODEL_PROVIDERS.items():
            provider_frame = QFrame()
            provider_frame.setStyleSheet("""
                QFrame {
                    background-color: #fafafa;
                    border: 1px solid #eee;
                    border-radius: 6px;
                }
            """)
            provider_layout = QVBoxLayout(provider_frame)
            provider_layout.setContentsMargins(12, 10, 12, 10)
            provider_layout.setSpacing(8)

            # 提供商名称
            name_label = QLabel(f"🔑 {provider_info['name']}")
            name_label.setStyleSheet("font-weight: bold; font-size: 13px; border: none;")
            provider_layout.addWidget(name_label)

            # API Key 输入
            key_layout = QHBoxLayout()
            key_label = QLabel("API Key:")
            key_label.setFixedWidth(70)
            key_label.setStyleSheet("color: #666; font-size: 12px;")
            key_layout.addWidget(key_label)

            key_input = QLineEdit()
            key_input.setPlaceholderText(provider_info["key_placeholder"])
            key_input.setEchoMode(QLineEdit.Password)
            key_input.setFixedHeight(32)
            key_input.setStyleSheet("""
                QLineEdit {
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    padding: 0 10px;
                    background-color: white;
                }
                QLineEdit:focus { border-color: #2196F3; }
            """)
            self.api_key_inputs[provider_id] = key_input
            key_layout.addWidget(key_input)

            # 显示/隐藏密钥按钮
            toggle_btn = QPushButton("👁")
            toggle_btn.setFixedSize(32, 32)
            toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f0f0f0;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                }
                QPushButton:hover { background-color: #e0e0e0; }
            """)
            toggle_btn.clicked.connect(lambda checked, inp=key_input: self._toggle_password(inp))
            key_layout.addWidget(toggle_btn)

            provider_layout.addLayout(key_layout)

            # Base URL 输入（可选）
            url_layout = QHBoxLayout()
            url_label = QLabel("Base URL:")
            url_label.setFixedWidth(70)
            url_label.setStyleSheet("color: #666; font-size: 12px;")
            url_layout.addWidget(url_label)

            url_input = QLineEdit()
            url_input.setPlaceholderText(f"默认: {provider_info['base_url']}")
            url_input.setFixedHeight(32)
            url_input.setStyleSheet("""
                QLineEdit {
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    padding: 0 10px;
                    background-color: white;
                }
                QLineEdit:focus { border-color: #2196F3; }
            """)
            self.base_url_inputs[provider_id] = url_input
            url_layout.addWidget(url_input)

            provider_layout.addLayout(url_layout)
            layout.addWidget(provider_frame)

        # 提示信息
        tip_label = QLabel(
            "💡 提示：API 密钥会安全保存在本地配置文件中。\n"
            "   也可以通过环境变量设置，如 ANTHROPIC_API_KEY、OPENAI_API_KEY 等。"
        )
        tip_label.setStyleSheet("color: #888; font-size: 11px; padding: 5px;")
        layout.addWidget(tip_label)

        parent_layout.addWidget(group)

    def _create_generation_settings(self, parent_layout):
        """创建生成设置区域"""
        group = QGroupBox("词汇生成设置")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: white;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
            QLabel {
                color: #555;
                font-size: 13px;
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
                border-color: #4CAF50;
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
                border-color: #4CAF50;
            }
            QCheckBox {
                font-size: 13px;
                color: #555;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid #ddd;
                background-color: #fafafa;
            }
            QCheckBox::indicator:checked {
                background-color: #4CAF50;
                border-color: #4CAF50;
            }
        """)

        layout = QFormLayout(group)
        layout.setContentsMargins(15, 20, 15, 15)
        layout.setSpacing(12)

        # 默认生成数量
        self.count_spin = QSpinBox()
        self.count_spin.setStyle(QStyleFactory.create('Fusion'))
        self.count_spin.setRange(5, 30)
        self.count_spin.setValue(10)
        self.count_spin.setFixedHeight(32)
        self.count_spin.setFixedWidth(100)
        layout.addRow("默认生成数量:", self.count_spin)

        # 默认难度
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.setStyle(QStyleFactory.create('Fusion'))
        self.difficulty_combo.addItem("初级 (A1-A2)", "beginner")
        self.difficulty_combo.addItem("中级 (B1-B2)", "intermediate")
        self.difficulty_combo.addItem("高级 (C1)", "advanced")
        self.difficulty_combo.setFixedHeight(32)
        self.difficulty_combo.setFixedWidth(150)
        layout.addRow("默认难度:", self.difficulty_combo)

        # 自动同步
        self.auto_sync_cb = QCheckBox("生成后自动同步到数据库")
        self.auto_sync_cb.setChecked(True)
        layout.addRow("", self.auto_sync_cb)

        parent_layout.addWidget(group)

    def _toggle_password(self, line_edit: QLineEdit):
        """切换密码显示/隐藏"""
        if line_edit.echoMode() == QLineEdit.Password:
            line_edit.setEchoMode(QLineEdit.Normal)
        else:
            line_edit.setEchoMode(QLineEdit.Password)

    def _on_provider_changed(self, index):
        """提供商改变时更新模型列表"""
        provider_id = self.provider_combo.currentData()
        if provider_id and provider_id in MODEL_PROVIDERS:
            provider_info = MODEL_PROVIDERS[provider_id]

            # 更新模型列表
            self.model_combo.clear()
            for model in provider_info["models"]:
                self.model_combo.addItem(model["name"], model["id"])

            # 更新状态
            if self.config.is_provider_configured(provider_id):
                self.status_label.setText("✅ 已配置")
                self.status_label.setStyleSheet("color: #4CAF50; font-size: 12px;")
            else:
                self.status_label.setText("⚠️ 未配置 API Key")
                self.status_label.setStyleSheet("color: #FF9800; font-size: 12px;")

    def _load_settings(self):
        """加载设置"""
        # 加载 API 密钥
        for provider_id, key_input in self.api_key_inputs.items():
            api_key = self.config.get_api_key(provider_id)
            if api_key:
                key_input.setText(api_key)

        # 加载 Base URL
        for provider_id, url_input in self.base_url_inputs.items():
            base_url = self.config._config.get("base_urls", {}).get(provider_id, "")
            if base_url:
                url_input.setText(base_url)

        # 加载当前提供商和模型
        active_provider = self.config.get_active_provider()
        for i in range(self.provider_combo.count()):
            if self.provider_combo.itemData(i) == active_provider:
                self.provider_combo.setCurrentIndex(i)
                break

        # 触发模型列表更新
        self._on_provider_changed(self.provider_combo.currentIndex())

        # 设置当前模型
        active_model = self.config.get_active_model()
        for i in range(self.model_combo.count()):
            if self.model_combo.itemData(i) == active_model:
                self.model_combo.setCurrentIndex(i)
                break

        # 加载生成设置
        gen_settings = self.config.get_generation_settings()
        self.count_spin.setValue(gen_settings.get("default_count", 10))

        difficulty = gen_settings.get("default_difficulty", "intermediate")
        for i in range(self.difficulty_combo.count()):
            if self.difficulty_combo.itemData(i) == difficulty:
                self.difficulty_combo.setCurrentIndex(i)
                break

        self.auto_sync_cb.setChecked(gen_settings.get("auto_sync", True))

    def _save_settings(self):
        """保存设置"""
        # 保存 API 密钥
        for provider_id, key_input in self.api_key_inputs.items():
            api_key = key_input.text().strip()
            if api_key:
                self.config.set_api_key(provider_id, api_key)

        # 保存 Base URL
        for provider_id, url_input in self.base_url_inputs.items():
            base_url = url_input.text().strip()
            if base_url:
                self.config.set_base_url(provider_id, base_url)

        # 保存当前提供商和模型
        self.config.set_active_provider(self.provider_combo.currentData())
        self.config.set_active_model(self.model_combo.currentData())

        # 保存生成设置
        gen_settings = {
            "default_count": self.count_spin.value(),
            "default_difficulty": self.difficulty_combo.currentData(),
            "auto_sync": self.auto_sync_cb.isChecked()
        }
        self.config.set_generation_settings(gen_settings)

        QMessageBox.information(self, "保存成功", "设置已保存")
        self.settings_saved.emit()
