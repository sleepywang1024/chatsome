from datetime import datetime
from sqlalchemy import create_engine, select, update, delete, func
from sqlmodel import SQLModel, Session
from app.models import User, Chat, ChatMessage, MessageSource, ChatStatus
from app.config import settings
from app.SQLService import SQLService, with_transaction, without_transaction

db_engine = create_engine(settings.DATABASE_URL, echo=True)


class ChatDBService(SQLService):
    """聊天数据库服务类，继承自SQLService，提供聊天相关的数据库操作"""
    
    @with_transaction
    def create_chat(self, user_id: int, title: str) -> Chat:
        """创建聊天"""
        chat = Chat(title=title, user_id=user_id)
        session = self.get_session()
        session.add(chat)
        session.flush()
        return chat
    
    @with_transaction
    def delete_chat_logically(self, chat_id: int) -> Chat:
        """逻辑删除聊天"""
        session = self.get_session()
        chat = session.get(Chat, chat_id)
        if chat:
            chat.status = ChatStatus.deleted
        return chat
    
    @with_transaction
    def update_chat_title(self, chat_id: int, title: str) -> Chat:
        """更新聊天标题"""
        session = self.get_session()
        chat = session.get(Chat, chat_id)
        if chat:
            chat.title = title
            chat.updated_at = datetime.now()
        return chat
    
    @with_transaction
    def update_chat_by_message(self, chat_id: int, message_count: int = 2) -> int:
        """根据消息更新聊天统计"""
        session = self.get_session()
        statement = (
            update(Chat)
            .where(Chat.id == chat_id)
            .values(
                message_count=Chat.message_count + message_count,
                last_message_at=func.now(),
                updated_at=func.now()
            )
        )
        ret = session.exec(statement)
        return ret.rowcount
    
    @with_transaction
    def append_chat_message(self, content: str, chat_id: int, source: MessageSource) -> ChatMessage:
        """添加聊天消息"""
        msg = ChatMessage(chat_id=chat_id, content=content, source=source)
        session = self.get_session()
        session.add(msg)
        session.flush()
        return msg
    
    # def load_chat_messages(self, chat_id: int):
    #     """加载聊天消息（不需要事务）"""
    #     def operation(session):
    #         statement = (
    #             select(ChatMessage)
    #             .where(ChatMessage.chat_id == chat_id)
    #             .order_by(ChatMessage.created_at.asc())
    #         )
    #         return session.exec(statement).scalars().all()
    #     return self._execute_without_transaction(operation)
    @without_transaction
    def load_chat_messages(self, chat_id: int):
        """加载聊天消息（不需要事务）"""

        session = self.get_session()
        statement = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(ChatMessage.created_at.asc())
        )
        return session.exec(statement).scalars().all()
    
    # def load_chats_of_user(self, user_id: int):
    #     """加载用户的聊天列表（不需要事务）"""
    #     def operation(session):
    #         statement = (
    #             select(Chat)
    #             .where(Chat.user_id == user_id)
    #             .where(Chat.status != ChatStatus.deleted)
    #             .order_by(Chat.updated_at.desc())
    #         )
    #         return session.exec(statement).scalars().all()
    #     return self._execute_without_transaction(operation)

    @without_transaction
    def load_chats_of_user(self, user_id: int):
        """加载用户的聊天列表（不需要事务）"""

        session = self.get_session()
        statement = (
            select(Chat)
            .where(Chat.user_id == user_id)
            .where(Chat.status != ChatStatus.deleted)
            .order_by(Chat.updated_at.desc())
        )
        return session.exec(statement).scalars().all()

    @with_transaction
    def checkin_user(self, user: User) -> User:
        """注册用户"""
        session = self.get_session()
        session.add(user)
        session.flush()
        return user

    @with_transaction
    def delete_user_physical(self, userid: int) -> User:
        """删除用户"""
        session = self.get_session()
        user = session.get(User, userid)
        if user:
            session.delete(user)
            session.flush()
        return user

    @with_transaction
    def checkout_user(self, user_account: str) -> int:
        """注销用户"""
        session = self.get_session()
        statement = (
            delete(User)
            .where((User.username == user_account)
                       | (User.email == user_account)
                       | (User.phone == user_account))
        )
        ret = session.exec(statement)
        return ret.rowcount
    
    def load_user(self, user_account: str):
        """加载用户（不需要事务）"""
        def operation(session):
            statement = (
                select(User)
                .where((User.username == user_account)
                       | (User.email == user_account)
                       | (User.phone == user_account))
            )
            return session.exec(statement).scalars().first()
        return self._execute_without_transaction(operation)

    def delete_chat(self,chat_id:int)->Chat|None:
        session = self.get_session()
        chat = session.get(Chat, chat_id)
        if chat:
            session.delete(chat)
            session.flush()

        return chat

# 创建全局数据库服务实例
db_service = ChatDBService(db_engine)

if __name__ == "__main__":
    SQLModel.metadata.drop_all(db_engine)
    SQLModel.metadata.create_all(db_engine)  # todo 开发创建、生产绕开