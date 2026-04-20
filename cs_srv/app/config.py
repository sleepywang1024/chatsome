from dotenv import load_dotenv

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

load_dotenv()

class Settings(BaseSettings):
    database_url: str = Field(alias="MYSQL_CHAT_SOME_URL")
    checkpointer_url: str = Field(alias="MYSQL_CHECKPOINT_URL")
    llm_api_key: str = Field(alias="DEEPSEEK_API_KEY")
    llm_model: str = Field(default="qwen3-max-2026-01-23")
    llm_base_url: str = Field(default="https://dashscope.aliyuncs.com/compatible-mode/v1")
    tavily_api_key:str = Field(alias="TAVILY_API_KEY")

    localhost_web_proxy_enabled: bool = Field(default=True)

    SECRET_KEY: str = "your-secret-key-here"  # 生产环境应使用环境变量
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # token 过期时间


    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
    )

settings = Settings()
memory_saver = None


def init_checkpoint_tables():
    """首次启动时执行，创建 checkpoint 相关表"""
    from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
    with PyMySQLSaver.from_conn_string(settings.checkpointer_url) as cp:
        cp.setup()

def get_checkpointer():
    # from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
    # return PyMySQLSaver.from_conn_string(settings.checkpointer_url)
    global memory_saver
    if memory_saver is None:
        from langgraph.checkpoint.memory import MemorySaver
        memory_saver = MemorySaver()
    return memory_saver


if __name__ == "__main__":
    init_checkpoint_tables()
    print(settings)