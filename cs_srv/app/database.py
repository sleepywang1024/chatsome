from datetime import datetime
from sqlalchemy import create_engine, select, update,delete, func
from sqlmodel import SQLModel, Session
from app.models import User, Chat, ChatMessage, MessageSource, ChatStatus
from app.config import settings

db_engine = create_engine(settings.DATABASE_URL, echo=True)

def create_chat(user_id:int, title:str):
    chat = Chat(title=title, user_id=user_id)
    with(Session(db_engine)) as session:
        session.add(chat)
        session.commit()
        session.refresh(chat)
    return chat

def delete_chat_logically(chat_id:int):
    with(Session(db_engine)) as session:
        chat = session.get(Chat, chat_id)
        chat.status = ChatStatus.deleted
        session.commit()
    return chat

def update_chat_title(chat_id:int,title:str):
    with(Session(db_engine)) as session:
        chat = session.get(Chat, chat_id)
        chat.title = title
        chat.updated_at = datetime.now()
        session.commit()
    return chat


def   update_chat_by_message(chat_id:int, message_count:int = 2):
    with(Session(db_engine)) as session:
        statement = (
            update(Chat)
            .where(Chat.id == chat_id)
            .values(
                message_count=Chat.message_count + message_count,
                last_message_at=func.now(),  # 数据库函数
                updated_at=func.now()  # 如果是数据库自动更新，这行不需要
            )
        )
        ret = session.exec(statement)
        session.commit()
        return ret.rowcount

def append_chat_message(content:str, chat_id:int, source: MessageSource) -> ChatMessage:
    msg = ChatMessage(chat_id=chat_id, content=content, source=source)
    with(Session(db_engine)) as session:
        session.add(msg)
        session.commit()
        session.refresh(msg)
    return msg

def load_chat_messages(chat_id:int):
    with(Session(db_engine)) as session:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(ChatMessage.created_at.asc())
        )

        results = session.exec(statement).scalars().all()   #    # 使用 scalars() 确保返回模型对象而不是元组
        # print(f"\n result is :{results}")
        return results

def load_chats_of_user(user_id:int):
    with(Session(db_engine)) as session:
        statement = (
            select(Chat)
            .where(Chat.user_id == user_id)
            .where(Chat.status != ChatStatus.deleted)
            .order_by(Chat.updated_at.desc())
        )

        results = session.exec(statement).scalars().all()
        return results

def checkin_user(user:User):
    with(Session(db_engine)) as session:
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

def checkout_user(username:str):
    with(Session(db_engine)) as session:
        statement = (
            delete(User)
            .where(User.username == username)
        )
        ret = session.exec(statement)
        session.commit()
        return ret.rowcount

def load_user(user_account: str):
    with(Session(db_engine)) as session:
        statement = (
            select(User)
            .where((User.username == user_account)
                   | (User.email == user_account)
                   | (User.phone == user_account))
        )

        return session.exec(statement).scalars().first()

if __name__ == "__main__":
    SQLModel.metadata.drop_all(db_engine)
    SQLModel.metadata.create_all(db_engine) #todo 开发创建、生产绕开