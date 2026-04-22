from itertools import count

import pytest
from pydantic import ValidationError
from sqlmodel import Session,text
from sqlalchemy import select

from app.SQLService import with_transaction
from app.database import db_engine, db_service, ChatDBService
from app.models import *

def test_user_session_cache():
    with Session(db_engine) as session:
        user = User(username="Test", email="test@example.com")

        assert user.id is None
        session.add(user)  # 此时只是将对象标记为"待插入"
        assert user.id is None

        # 此时执行查询，可以看到未提交的数据
        result = session.exec(select(User).where(User.email == "test@example.com")).first()
        assert user.id is not None

        session.rollback()  # 此时才真正执行 INSERT 语句

def test_field_max_length():
    #donot raise ValidationError
    u = UserBase(username="Test short" , email="")

    with pytest.raises(ValidationError) as exc_info:
        u = UserBase(username="Test"*10, email="")
    assert "String should have at most 32 characters" in str(exc_info.value)

    #donot raise ValidationError because of database User
    u = User(username="Test" * 10, email="")

def test_insert_update_delete_user():
    with(Session(db_engine)) as session:
        """测试更新用户"""
        # 首先创建一个用户
        new_user = User(username="Bob", email="bob@example.com")
        session.add(new_user)
        session.commit()
        session.refresh(new_user)

        # 确保我们使用同一个 session 中的对象进行更新
        # 不要重新查询，直接使用 new_user
        new_user.username = "Updated Bob"
        new_user.email = "updated_bob@example.com"

        # 由于对象已经在 session 中，不需要再次 add
        session.commit()
        session.refresh(new_user)

        # 验证更新后的值
        assert new_user.username == "Updated Bob"
        assert new_user.email == "updated_bob@example.com"

        # 删除操作 - 使用 new_user 对象（它仍然是 session 中的持久化对象）
        session.delete(new_user)
        session.commit()

        # 验证删除
        deleted_user = session.exec(select(User).where(User.id == new_user.id)).first()
        assert deleted_user is None


def test_insert_update_delete_user2():
    with(Session(db_engine)) as session:
        """测试更新用户"""
        # 首先创建一个用户
        new_user = User(username="Bob", email="bob@example.com")
        session.add(new_user)
        session.commit()
        session.refresh(new_user)

        #get后修改更符合业务场景
        new_user = session.get(User, new_user.id)
        new_user.username = "Updated Bob"
        new_user.email = "updated_bob@example.com"

        # 由于对象已经在 session 中，不需要再次 add
        session.commit()
        session.refresh(new_user)

        # 验证更新后的值
        assert new_user.username == "Updated Bob"
        assert new_user.email == "updated_bob@example.com"

        #get后删除更符合业务场景
        new_user = session.get(User, new_user.id)
        # 删除操作 - 使用 new_user 对象（它仍然是 session 中的持久化对象）
        session.delete(new_user)
        session.commit()

        # 验证删除
        deleted_user = session.exec(select(User).where(User.id == new_user.id)).first()
        assert deleted_user is None

def test_insert_delete_chat_message():
    with(Session(db_engine)) as session:
        msg = ChatMessage(chat_id=0, content="hello llm", source=MessageSource.human)
        session.add(msg)
        session.commit()
        session.refresh(msg)
        assert msg.id is not None

        # get后删除更符合业务场景
        msg = session.get(ChatMessage, msg.id)
        # 删除操作 - 使用 new_user 对象（它仍然是 session 中的持久化对象）
        session.delete(msg)
        session.commit()

        # 验证删除
        msg = session.exec(select(User).where(ChatMessage.id == msg.id)).first()
        assert msg is None

def test_query_chat_message():
    chat_id = 1
    with(Session(db_engine)) as session:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(ChatMessage.created_at.desc())
        )

        results = session.exec(statement).scalars().all()
        assert len(results)==0 or not isinstance(results[0], tuple)
        print(f"\n result is :{results}")
        return results

def test_chats_of_user():
    results = db_service.load_chats_of_user(1)
    assert len(results)==0 or not isinstance(results[0], tuple)
    return results

def test_create_delete_update_chat():
    chat = db_service.create_chat(title="new chat title",user_id=1)
    assert chat.id > 0

    ret = db_service.update_chat_by_message(chat.id, 2)
    assert ret == 1

    db_service.delete_chat_logically(chat.id)

    with(Session(db_engine)) as session:
        chat = session.get(Chat, chat.id)
        session.delete(chat)
        session.commit()

    ret = db_service.update_chat_by_message(chat.id, 2)
    assert ret == 0


def test_checkin_user():
    user = User(username="test12345——12345", password="123456")
    user = db_service.checkin_user(user)
    assert user.id is not None
    print(user)
    assert db_service.checkout_user(user.username) == 1

def test_select_sql():
    with Session(db_engine) as session:
        all = session.exec(text('select * from user where id = :id'), params={"id": 1}).all()
        assert all is not None
        print(all)

def test_with_transaction():
    chat = db_service.create_chat(user_id=1,title="test chat")
    print("create chat:",chat)
    db_service.update_chat_title(chat_id=chat.id, title=chat.title + "_new")
    chat = db_service.delete_chat(chat_id=chat.id)
    print("delete chat:",chat)

def test_with_transaction2():
    class TestDBService(ChatDBService):

        @with_transaction
        def deal_chat(self,user_id:int, title:str) ->Chat|None:
            chat = self.create_chat(user_id=user_id,title=title);
            self.update_chat_title(chat_id=chat.id,title=title+"_new")
            return self.delete_chat(chat_id=chat.id);

    db_service = TestDBService(db_engine)
    chat = db_service.deal_chat(user_id=1,title="test chat")
