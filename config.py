"""
配置管理模块

支持多种大模型 API 配置
"""
import os
import json
from pathlib import Path
from typing import Dict, Optional

# 配置文件路径
CONFIG_DIR = Path(__file__).parent / "config"
CONFIG_FILE = CONFIG_DIR / "settings.json"


# 支持的模型提供商配置
MODEL_PROVIDERS = {
    "anthropic": {
        "name": "Anthropic (Claude)",
        "base_url": "https://api.anthropic.com",
        "models": [
            {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
            {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
            {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku"},
        ],
        "default_model": "claude-sonnet-4-20250514",
        "key_prefix": "sk-ant-",
        "key_placeholder": "sk-ant-xxx..."
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "models": [
            {"id": "gpt-4o", "name": "GPT-4o"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
        ],
        "default_model": "gpt-4o-mini",
        "key_prefix": "sk-",
        "key_placeholder": "sk-xxx..."
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "models": [
            {"id": "deepseek-chat", "name": "DeepSeek Chat"},
            {"id": "deepseek-coder", "name": "DeepSeek Coder"},
        ],
        "default_model": "deepseek-chat",
        "key_prefix": "sk-",
        "key_placeholder": "sk-xxx..."
    },
    "moonshot": {
        "name": "Moonshot (月之暗面)",
        "base_url": "https://api.moonshot.cn/v1",
        "models": [
            {"id": "moonshot-v1-8k", "name": "Moonshot V1 8K"},
            {"id": "moonshot-v1-32k", "name": "Moonshot V1 32K"},
            {"id": "moonshot-v1-128k", "name": "Moonshot V1 128K"},
        ],
        "default_model": "moonshot-v1-8k",
        "key_prefix": "sk-",
        "key_placeholder": "sk-xxx..."
    },
    "siliconflow": {
        "name": "SiliconFlow (硅基流动)",
        "base_url": "https://api.siliconflow.cn/v1",
        "models": [
            {"id": "Qwen/Qwen2.5-7B-Instruct", "name": "Qwen 2.5 7B"},
            {"id": "Qwen/Qwen2.5-72B-Instruct", "name": "Qwen 2.5 72B"},
            {"id": "deepseek-ai/DeepSeek-V2.5", "name": "DeepSeek V2.5"},
        ],
        "default_model": "Qwen/Qwen2.5-7B-Instruct",
        "key_prefix": "sk-",
        "key_placeholder": "sk-xxx..."
    },
    "zhipu": {
        "name": "智谱 AI",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "models": [
            {"id": "glm-4-flash", "name": "GLM-4 Flash (免费)"},
            {"id": "glm-4", "name": "GLM-4"},
            {"id": "glm-4-plus", "name": "GLM-4 Plus"},
        ],
        "default_model": "glm-4-flash",
        "key_prefix": "",
        "key_placeholder": "xxx.xxx..."
    }
}

# 默认配置
DEFAULT_CONFIG = {
    "api_keys": {},
    "base_urls": {},
    "active_provider": "anthropic",
    "active_model": "claude-sonnet-4-20250514",
    "generation_settings": {
        "default_count": 10,
        "default_difficulty": "intermediate",
        "auto_sync": True
    }
}


class ConfigManager:
    """配置管理器"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._config = None
        self._load_config()

    def _load_config(self):
        """加载配置"""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    self._config = json.load(f)
                # 合并默认配置（处理新增字段）
                for key, value in DEFAULT_CONFIG.items():
                    if key not in self._config:
                        self._config[key] = value
            except Exception as e:
                print(f"加载配置失败: {e}")
                self._config = DEFAULT_CONFIG.copy()
        else:
            self._config = DEFAULT_CONFIG.copy()
            self._save_config()

    def _save_config(self):
        """保存配置"""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, ensure_ascii=False, indent=2)

    def get_api_key(self, provider: str) -> Optional[str]:
        """获取 API 密钥"""
        # 优先从环境变量获取
        env_key = os.environ.get(f"{provider.upper()}_API_KEY")
        if env_key:
            return env_key
        return self._config.get("api_keys", {}).get(provider)

    def set_api_key(self, provider: str, api_key: str):
        """设置 API 密钥"""
        if "api_keys" not in self._config:
            self._config["api_keys"] = {}
        self._config["api_keys"][provider] = api_key
        self._save_config()

    def get_base_url(self, provider: str) -> str:
        """获取 API Base URL"""
        custom_url = self._config.get("base_urls", {}).get(provider)
        if custom_url:
            return custom_url
        return MODEL_PROVIDERS.get(provider, {}).get("base_url", "")

    def set_base_url(self, provider: str, base_url: str):
        """设置自定义 Base URL"""
        if "base_urls" not in self._config:
            self._config["base_urls"] = {}
        self._config["base_urls"][provider] = base_url
        self._save_config()

    def get_active_provider(self) -> str:
        """获取当前激活的提供商"""
        return self._config.get("active_provider", "anthropic")

    def set_active_provider(self, provider: str):
        """设置激活的提供商"""
        self._config["active_provider"] = provider
        # 同时设置默认模型
        if provider in MODEL_PROVIDERS:
            self._config["active_model"] = MODEL_PROVIDERS[provider]["default_model"]
        self._save_config()

    def get_active_model(self) -> str:
        """获取当前激活的模型"""
        return self._config.get("active_model", "claude-sonnet-4-20250514")

    def set_active_model(self, model: str):
        """设置激活的模型"""
        self._config["active_model"] = model
        self._save_config()

    def get_generation_settings(self) -> dict:
        """获取生成设置"""
        return self._config.get("generation_settings", DEFAULT_CONFIG["generation_settings"])

    def set_generation_settings(self, settings: dict):
        """设置生成配置"""
        self._config["generation_settings"] = settings
        self._save_config()

    def is_provider_configured(self, provider: str) -> bool:
        """检查提供商是否已配置"""
        return bool(self.get_api_key(provider))

    def get_configured_providers(self) -> list:
        """获取已配置的提供商列表"""
        return [p for p in MODEL_PROVIDERS.keys() if self.is_provider_configured(p)]

    def get_all_config(self) -> dict:
        """获取全部配置（用于调试）"""
        return self._config.copy()


# 全局配置实例
config = ConfigManager()
