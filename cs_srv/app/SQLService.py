import threading
from typing import Callable
from sqlalchemy import Engine
from sqlmodel import SQLModel, Session
# import logging
import functools
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)
_thread_local_session_ = threading.local()

def _create_session_context(func, auto_commit=True):
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if not isinstance(self, SQLService):
            raise ValueError("with session context decorator only supports SQLService")

        # 目前只支持一个线程一个数据库的事务，已经满足绝大多数场景。支持多个数据库可以考虑按到_db_engine_检查是否有session，没有则创建一个
        if hasattr(_thread_local_session_, "session"):
            return func(self, *args, **kwargs)

        session = Session(self._db_engine_)
        _thread_local_session_.session = session

        with session:
            print(f"start session context: {func.__name__}")
            try:
                result = func(self, *args, **kwargs)

                # 对于返回SQLModel对象的函数，需要处理detached instance问题
                if isinstance(result, SQLModel):
                    data = result.model_dump()  # original.dict() 在旧版本
                    result = type(result)(**data)  # result.__class__.model_validate(data)

                if auto_commit:
                    session.commit()

                return result
            except Exception as e:
                if auto_commit:
                    session.rollback()
                    print(f"rollback transaction: {func.__name__}, error: {e}")
                raise e
            finally:
                delattr(_thread_local_session_, 'session')
                print(f"end session context: {func.__name__}")
    return wrapper

def with_transaction(func: Callable) -> Callable:
    """事务装饰器，确保多个操作在同一事务中执行"""
    return _create_session_context(func, auto_commit=True)

def without_transaction(func: Callable) -> Callable:
    """事务装饰器，不使用事务，用于查询等曹组"""
    return _create_session_context(func, auto_commit=False)

class SQLService:
    def __init__(self,engine:Engine):
        self._db_engine_ = engine

    def get_session(self) -> Session:
        """获取当前会话（优先使用事务会话，否则创建临时会话）"""
        if hasattr(_thread_local_session_, "session"):
            return _thread_local_session_.session
        return Session(self._db_engine_)

    def _execute_without_transaction(self, operation):
        """执行不需要事务的操作（如查询）"""
        with Session(self._db_engine_) as session:
            return operation(session)

