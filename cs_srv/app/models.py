from datetime import datetime
from enum import Enum
from sqlmodel import SQLModel, Field
from typing import Optional

# metadata = MetaData()

class UserBase(SQLModel):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, max_length=32)  # index=True 创建索引
    email: Optional[str] = Field(default=None,max_length=64)  # unique=True 创建唯一约束
    phone: Optional[str] = Field(default=None, max_length=12)
    password: Optional[str] = Field(default=None, max_length=256)
    status: int = Field(default=0)
    created_at: Optional[datetime] = Field(default=datetime.now())
    updated_at: Optional[datetime] = Field(default=datetime.now())

# 定义数据模型
class User(UserBase, table=True):
    # __table_args__ = {"extend_existing": True}
    # __metadata__ = metadata
    pass

class ChatStatus(int, Enum):
    normal = 0
    deleted = 1


class Chat(SQLModel, table=True):
    # __table_args__ = {"extend_existing": True}
    # __metadata__ = metadata

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None,) #foreign_key='user.id'
    title: str = Field(index=True)
    message_count: int = Field(default=0)
    last_message_at: Optional[datetime] = Field(default=datetime.now())
    status: ChatStatus = Field(default=ChatStatus.normal, description="0:正常，1:删除")
    created_at: Optional[datetime] = Field(default=datetime.now())
    updated_at: Optional[datetime] = Field(default=datetime.now())


class MessageSource(int, Enum):
    human = 0
    assistant = 1


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chat_message"  # 明确指定表名字
    # __table_args__ = {"extend_existing": True}
    # __metadata__ = metadata

    id: Optional[int] = Field(default=None, primary_key=True)
    chat_id: Optional[int] = Field(default=None)    #foreign_key='chat.id'
    content: str = Field(max_length=8192)
    source: MessageSource = Field()
    created_at: Optional[datetime] = Field(default=datetime.now())

