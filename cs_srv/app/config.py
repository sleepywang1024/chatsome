import sys

from dotenv import load_dotenv
import os

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

load_dotenv()

class Settings(BaseSettings):
    # 数据库配置
    DATABASE_URL: str = Field(alias="DATABASE_URL")
    CHECKPOINTER_URL: str = Field(alias="CHECKPOINTER_URL")
    
    # LLM 配置
    LLM_API_KEY: str = Field(alias="LLM_API_KEY")
    LLM_MODEL: str = Field(default="qwen3-max-2026-01-23",alias="LLM_MODEL")
    LLM_BASE_URL: str = Field(default="https://dashscope.aliyuncs.com/compatible-mode/v1" ,alias="LLM_BASE_URL")

    # 搜索 API 配置
    TAVILY_API_KEY: str = Field(alias="TAVILY_API_KEY")
    
    # 追踪代理配置
    TRACE_PROXY_ENABLED: bool = Field(default=True)
    
    # JWT 配置
    SECRET_KEY: str = Field(alias="SECRET_KEY")
    ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True
    )

settings = Settings()
memory_saver = None


def init_checkpoint_tables():
    """首次启动时执行，创建 checkpoint 相关表"""
    from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
    with PyMySQLSaver.from_conn_string(settings.CHECKPOINTER_URL) as cp:
        cp.setup()

def get_checkpointer():
    # from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
    # return PyMySQLSaver.from_conn_string(settings.CHECKPOINTER_URL)
    global memory_saver
    if memory_saver is None:
        from langgraph.checkpoint.memory import MemorySaver
        memory_saver = MemorySaver()
    return memory_saver


import logging
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s %(levelname)s %(name)s %(message)s',
                    handlers=[
                        # logging.FileHandler('./app.log', encoding='utf-8'),
                        logging.StreamHandler(sys.stdout)
                    ],  force=True)

if __name__ == "__main__":
    init_checkpoint_tables()
    print(settings)