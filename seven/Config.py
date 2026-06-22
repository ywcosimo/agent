import os
from typing import Optional, Dict, Any
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path

class Config(BaseModel):
    # LLM配置
    
    default_provider: str = "auto"
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    api_key: Optional[str]
    base_url: Optional[str]
    default_model: Optional[str] 
    
    # 系统配置
    debug: bool = False
    log_level: str = "INFO"
    
    # 其他配置
    max_history_length: int = 100

    # 加载环境变量
    env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(env_path)

    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量创建配置"""
        return cls(
            debug=os.getenv("DEBUG", "false").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            temperature=float(os.getenv("TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("MAX_TOKENS")) if os.getenv("MAX_TOKENS") else None,
            default_model=os.getenv("MODEL_NAME"),
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL"),
        )