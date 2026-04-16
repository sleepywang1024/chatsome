
## 26-04-09
- 保留 LLM 会话状态 checkpointer      OK
- 流式输出
- 保留5轮沟通，超出summary             OK
- 支持搜索工具            OK
- 支持环境控制（删除聊天）
- 认证&授权
- 用户设置
- 完整前端页面
  - 能问答   ok
  - 能流式
  - 对话列表
- 使用说明 & 开源上传(gitee & github)

- 技术重构
  - 生成 requirements.txt
  - 使用Pydantic settings
```python     
# config.py
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    database_url: str = Field(default="sqlite:///./sql_app.db", env="DATABASE_URL")
    secret_key: str = Field(default="change-this-in-production", env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    debug: bool = Field(default=False, env="DEBUG")
    
    class Config:
        env_file = ".env"

settings = Settings()
```
  - 提供.env.example
  - todo(plan) 公用
  - delete 垃圾 test.ipynb
  - 
