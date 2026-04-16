import os
from dotenv import load_dotenv
from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver

load_dotenv()

MYSQL_CHECKPOINT_URL = "mysql+pymysql://root:root@localhost:3306/chatsome_db?charset=utf8mb4"
MYSQL_CHAT_SOME_URL = os.getenv("MYSQL_CHAT_SOME_URL")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")

def init_checkpoint_tables():
    """首次启动时执行，创建 checkpoint 相关表"""
    with PyMySQLSaver.from_conn_string(MYSQL_CHECKPOINT_URL) as cp:
        cp.setup()

def get_checkpointer():
    return PyMySQLSaver.from_conn_string(MYSQL_CHECKPOINT_URL)



if __name__ == "__main__":
    init_checkpoint_tables()