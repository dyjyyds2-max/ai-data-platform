from pydantic_settings import BaseSettings
from pathlib import Path
import os


class Settings(BaseSettings):
    # DashScope 配置
    DASHSCOPE_API_KEY: str = ""

    # 文件上传配置
    UPLOAD_DIR: str = str(Path(__file__).parent.parent / "uploads")
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB

    # 数据库配置
    DATABASE_URL: str = "sqlite:///./data_platform.db"

    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 9901

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# 确保上传目录存在
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
