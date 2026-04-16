from fastapi import FastAPI,Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from starlette.responses import StreamingResponse

from app.database import append_chat_message, load_chat_messages, load_chats_of_user, create_chat, \
    delete_chat_logically, update_chat_title, update_chat_by_message
from app.config import get_checkpointer
from app.agent import create_chat_agent, create_stream_executor
from app.models import MessageSource

app = FastAPI(root_path="/api")

# 允许跨域（开发阶段用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "欢迎来到聊点什么！"}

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

@app.post("/chat/{chat_id}/stream")
async def stream_chat_message(content:str,chat_id:int=0):
    print(f"content and chat_id is :{content} {chat_id}")
    if chat_id == 0:
        #todo new
        pass

    msg = append_chat_message(content, chat_id, MessageSource.human)

    with get_checkpointer() as checkpointer:
        agent_executor = create_stream_executor(checkpointer)

        async def event_generator():
            token_list = []
            chat_config = {"configurable": {"thread_id": f"{chat_id}"}}
            async for event in agent_executor.astream_events(
                    {
                        "messages": [{
                            "role": "user",
                            "content": content
                        }]},
                    config=chat_config,
                    version="v2"):

                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    token = chunk.content  # 当前 token 文本
                    if token:
                        # SSE 格式：data: <内容>\n\n
                        token_list.append(token)
                        yield f"data: {token}\n\n"
                elif event["event"] == "on_chat_model_end":
                    append_chat_message("".join(token_list), chat_id, MessageSource.assistant)
                    yield "data: [DONE]\n\n"
                    break
            # 流结束标记（前端据此关闭连接）
            # yield "data: [DONE]\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream"
        )

# 运行异步主函数
if __name__ == "__main__":
    import asyncio
    async def main():
        result = await send_chat_message("hello，你是谁啊")
        print(result)

    asyncio.run(main())