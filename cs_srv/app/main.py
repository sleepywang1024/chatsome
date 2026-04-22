import json
from fastapi import FastAPI,Body
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessageChunk
from pydantic import BaseModel

from starlette.responses import StreamingResponse

from app.database import db_service
from app.config import get_checkpointer
from app.agent import create_chat_agent
from app.models import MessageSource,User

app = FastAPI(root_path="/api")

# 允许跨域（开发阶段用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi import Depends, HTTPException, status, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.database import db_engine
from app.models import User
from app.utils import verify_token, verify_password, create_access_token, get_password_hash
from datetime import datetime, timedelta
from app.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth")  # 登录接口路径

def get_current_user(token: str = Depends(oauth2_scheme), response: Response = None):
    print("token is ",token)
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="请先登录",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = verify_token(token)
    if payload is None:
        raise credentials_exception

    username: str = payload.get("sub")  # JWT 中存储的用户名
    if username is None:
        raise credentials_exception

    user = db_service.load_user(username)
    if user is None:
        raise credentials_exception

    # 自动续约逻辑：当令牌剩余时间少于过期时间的一半时，生成新令牌
    if response:
        exp = payload.get("exp")
        if exp:
            current_time = datetime.utcnow().timestamp()
            time_remaining = exp - current_time
            half_expire_time = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60 / 2
            
            # 如果剩余时间少于过期时间的一半，生成新令牌
            if time_remaining < half_expire_time:
                new_token = create_access_token(data={"sub": username, "id": user.id})
                # 通过响应头返回新令牌
                response.headers["X-Refresh-Token"] = new_token

    return {"username": username,"user_id":user.id}

@app.get("/user/current")
def user_current(current_user: dict = Depends(get_current_user)):
    return current_user

@app.post("/user/login")
def login(form_data: OAuth2PasswordRequestForm= Depends()):
    return login(form_data.username, form_data.password)

def login(username:str,password:str):
    user = db_service.load_user(username)
    if not user or not verify_password(password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.username, "id": user.id})
    return {"access_token": access_token,
            "token_type": "bearer",
            "user_id":user.id,
            "username":user.username}

@app.get("/")
async def root():
    return {"message": "欢迎来到聊点什么！"}

@app.post("/user/checkin")
async def checkin(username:str= Body(...),password:str= Body(...)):
    if db_service.load_user(username) is not None:
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = User(username=username, password=get_password_hash(password))
    db_service.checkin_user(user)
    print("user is ",user)

    return login(username=username, password=password)

@app.post("/user/checkout")
async def checkout(username:str,password:str):
    return None

@app.post("/user/logout")
async def logout(usertoken:str):
    return None

@app.post("/user/setting")
async def setting():
    return None

@app.get("/chat/{chat_id}")
async def read_chat(chat_id:int):
    return db_service.load_chat_messages(chat_id)

@app.get("/chat/user/{user_id}")
async def chats_of_user(user_id:int):
    return db_service.load_chats_of_user(user_id)

@app.post("/chat/create")
async def chat_create(title:str= Body(...), user_id:int= Body(...),
    current_user: dict = Depends(get_current_user)):

    if user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权创建其他用户的聊天",
        )

    return db_service.create_chat(user_id=user_id, title=title)

@app.post("/chat/update/title")
async def chat_update_title(title:str= Body(...), chat_id:int= Body(...),
    current_user: dict = Depends(get_current_user)):
    return db_service.update_chat_title(chat_id=chat_id, title=title)

@app.post("/chat/delete/{chat_id}")
async def chat_delete(chat_id:int):
    return db_service.delete_chat_logically(chat_id)

class AskRequest(BaseModel):
    question: str
    chat_id: int = 0

@app.post("/ask")
async def send_chat_message(req: AskRequest,
    current_user: dict = Depends(get_current_user)):
    msg = db_service.append_chat_message(req.question, req.chat_id, MessageSource.human)
    db_service.update_chat_by_message(req.chat_id)

    with get_checkpointer() as checkpointer:
        agent = create_chat_agent(checkpointer)

        #通过thread_id加载langchain记录的聊天历史记录，配合checkpointer
        chat_config = {"configurable": {"thread_id": f"{req.chat_id}"}}

        response = agent.invoke({
            "messages": [{
                "role": "user",
                "content": req.question
            }]},
            config=chat_config
        )

        answer = response["messages"][-1].content

    db_service.append_chat_message(answer, req.chat_id, MessageSource.assistant)

    return {"question":msg,"answer":answer}

@app.post("/chat/stream")
async def stream_chat_message(req: AskRequest,current_user: dict = Depends(get_current_user)):
    content =req.question
    chat_id =req.chat_id
    print(f"content and chat_id is :{content} {chat_id}")

    msg = db_service.append_chat_message(content, chat_id, MessageSource.human)
    db_service.update_chat_by_message(chat_id)

    with get_checkpointer() as checkpointer:
        agent_executor = create_chat_agent(checkpointer,streaming=True)
        async def event_generator():
            token_list = []
            chat_config = {"configurable": {"thread_id": f"{chat_id}"}}
            async for chunk in agent_executor.astream(
                    {
                        "messages": [{
                            "role": "user",
                            "content": content
                        }]},
                    config=chat_config,
                    stream_mode = "messages",
                    version="v2"):

                msg, *rest = chunk["data"]
                if not isinstance(msg, AIMessageChunk) or len(msg.tool_calls) > 0:
                    continue

                token = msg.content  # 当前 token 文本
                token_list.append(token)
                delta = {"content": token}
                yield f"data: {json.dumps(delta, ensure_ascii=False)}\n\n"

            yield "data: [DONE]\n\n"
            db_service.append_chat_message("".join(token_list), chat_id, MessageSource.assistant)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )


# 运行异步主函数
if __name__ == "__main__":
    import asyncio
    async def main():
        # result = await send_chat_message("hello，你是谁啊")
        # print(result)

        with get_checkpointer() as checkpointer:
            agent = create_chat_agent(checkpointer, streaming=True)
            # 使用流式输出时必须指定thread_id
            config = {"configurable": {"thread_id": "your_thread_id"}}

            async for chunk in agent.astream(
                    {"messages": [{"role": "user", "content": "北京有什么好玩的地方？先进行web search再回答"}]},
                    config=config,
                    version="v2",
                    stream_mode="messages"
            ):
                msg,*rest = chunk["data"]
                if isinstance(msg, AIMessageChunk) and len(msg.tool_calls) == 0:
                    print("AIMessageChunk",type(chunk),chunk,"\r\n")
                else:
                    print("NOAIMessageChunk",type(chunk),chunk,"\r\n")
                    ...


    asyncio.run(main())