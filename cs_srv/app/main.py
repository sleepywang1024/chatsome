import json

from fastapi import FastAPI,Body
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessageChunk
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel

from starlette.responses import StreamingResponse

from app.database import append_chat_message, load_chat_messages, load_chats_of_user, create_chat, \
    delete_chat_logically, update_chat_title, update_chat_by_message, checkin_user, load_user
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

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.database import db_engine
from app.models import User
from app.utils import verify_token, verify_password, create_access_token, get_password_hash

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/")  # 登录接口路径

def get_current_user(token: str = Depends(oauth2_scheme)):
    print("token is ",token)
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = verify_token(token)
    if payload is None:
        raise credentials_exception

    username: str = payload.get("nm")  # JWT 中存储的用户名
    if username is None:
        raise credentials_exception

    # user = load_user(username)
    # if user is None:
    #     raise credentials_exception
    return {"username": username,"user_id":payload.get("id")}

@app.get("/user/current")
def user_current(current_user: dict = Depends(get_current_user)):
    return current_user

@app.post("/user/login")
def login(username:str= Body(...), password:str= Body(...)):
    user = load_user(username)
    print("user is ",user)

    if not user or not verify_password(password, user.pwd):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"nm": user.name,"id": user.id})
    return {"access_token": access_token,
            "token_type": "bearer",
            "user_id":user.id,
            "username":user.name}

@app.get("/")
async def root():
    return {"message": "欢迎来到聊点什么！"}

@app.post("/user/checkin")
async def checkin(username:str= Body(...),password:str= Body(...)):
    if load_user(username) is not None:
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = User(name=username, pwd=get_password_hash(password))
    checkin_user(user)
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
    return load_chat_messages(chat_id)

@app.get("/chat/user/{user_id}")
async def chats_of_user(user_id:int):
    return load_chats_of_user(user_id)

@app.post("/chat/create")
async def chat_create(title:str= Body(...), user_id:int= Body(...)):
    return create_chat(title=title, user_id=user_id)

@app.post("/chat/update/title")
async def chat_update_title(title:str= Body(...), chat_id:int= Body(...)):
    return update_chat_title(title=title, chat_id=chat_id)

@app.post("/chat/delete/{chat_id}")
async def chat_delete(chat_id:int):
    return delete_chat_logically(chat_id)

class AskRequest(BaseModel):
    question: str
    chat_id: int = 0

@app.post("/ask")
async def send_chat_message(req: AskRequest):
    msg = append_chat_message(req.question, req.chat_id, MessageSource.human)
    update_chat_by_message(req.chat_id)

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

    append_chat_message(answer, req.chat_id, MessageSource.assistant)

    return {"question":msg,"answer":answer}

@app.post("/chat/stream")
async def stream_chat_message(req: AskRequest):
    content =req.question
    chat_id =req.chat_id
    print(f"content and chat_id is :{content} {chat_id}")

    msg = append_chat_message(content, chat_id, MessageSource.human)
    update_chat_by_message(chat_id)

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
            append_chat_message("".join(token_list), chat_id, MessageSource.assistant)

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