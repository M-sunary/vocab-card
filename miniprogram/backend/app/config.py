"""
VocabFlow 后端配置
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "VocabFlow API"
    DEBUG: bool = True

    # 数据库配置 (默认使用 SQLite，方便本地开发)
    DATABASE_URL: str = "sqlite:///./vocabflow.db"

    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT 配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_DAYS: int = 30

    # 微信小程序配置
    WX_APP_ID: str = ""
    WX_APP_SECRET: str = ""

    # AI 配置
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env"


settings = Settings()
