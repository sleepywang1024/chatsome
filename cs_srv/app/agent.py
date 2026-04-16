from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_classic.agents import AgentExecutor
from langchain_core.callbacks import BaseCallbackHandler

from app.config import get_checkpointer, DEEPSEEK_API_KEY
from app.tools import tools

#StreamingCallbackHandler是旧式回调机制，线程不安全，异步场景下容易出现竞态问题
# class StreamingCallbackHandler(BaseCallbackHandler):
#     def on_llm_new_token(self, token: str, **kwargs):
#         print(token, end="", flush=True)#+f"[{kwargs}]"
#
#     def on_tool_start(self, serialized, input_str, **kwargs):
#         print(f"\n\n[使用工具: {serialized.get('name', 'unknown')}]")

#ChatOpenAI增加参数 callbacks=[StreamingCallbackHandler()]

def create_chat_agent(checkpointer):
    import httpx
    proxy_client = httpx.Client(
        proxy="http://127.0.0.1:8080",
        verify=False
    )
    proxy_async_client = httpx.AsyncClient(
        proxy="http://127.0.0.1:8080",
        verify=False
    )

    from langchain_openai import ChatOpenAI
    model = ChatOpenAI(
        model="qwen3-max-2026-01-23",
        api_key= DEEPSEEK_API_KEY,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        temperature=0.1,
        http_client=proxy_client,  # 关键：传递代理客户端
        http_async_client=proxy_async_client,  # 如果使用异步
    )

    service_agent = create_agent(
        model=model,
        tools=tools,
        system_prompt="""你是一名专业助手，能够根据用户需求提供解答或协助完成具体任务。在需要获取最新信息或查找资料时，你可使用网页搜索工具。
请始终以礼貌、清晰、专业的态度与用户沟通，并确保回应的准确性与实用性。""",
        checkpointer=checkpointer,
        middleware=[
            SummarizationMiddleware(
                model=model,
                # 触发条件：当对话达到1000 tokens时自动生成摘要
                trigger=[
                    ("tokens", 3000),
                    ("messages", 12)
                ],
                # 摘要后保留最近6条消息
                keep=("messages", 6),
                # 自定义摘要提示词 - 必须包含{messages}占位符
                summary_prompt=
                """
                请将以下对话摘要为结构化上下文，供后续助手继续服务用户使用。

                请重点保留：
                1. 用户身份、背景、长期偏好、禁忌或习惯
                2. 用户当前正在推进的任务、目标和上下文
                3. 已经确认的结论、决定、约束条件
                4. 未完成事项、下一步行动
                5. 关键实体：人名、公司、订单号、时间、地点、金额、产品名等
                6. 工具调用或查询结果中的最终结论

                请删除：
                1. 寒暄
                2. 重复内容
                3. 无长期价值的闲聊
                4. 已被后续内容推翻的信息

                对话内容：
                {messages}

                请用简洁、条目化的中文输出摘要。
                """
                ,
            )
        ]
    )

    return service_agent

def create_stream_executor(checkpointer):
    import httpx
    proxy_client = httpx.Client(
        proxy="http://127.0.0.1:8080",
        verify=False
    )
    proxy_async_client = httpx.AsyncClient(
        proxy="http://127.0.0.1:8080",
        verify=False
    )

    from langchain_openai import ChatOpenAI
    model = ChatOpenAI(
        model="qwen3-max-2026-01-23",
        api_key= DEEPSEEK_API_KEY,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        temperature=0.1,
        http_client=proxy_client,  # 关键：传递代理客户端
        http_async_client=proxy_async_client,  # 如果使用异步
        streaming=True,
    )

    service_agent = create_agent(
        model=model,
        tools=tools,
        system_prompt="""你是一名专业助手，能够根据用户需求提供解答或协助完成具体任务。在需要获取最新信息或查找资料时，你可使用网页搜索工具。
请始终以礼貌、清晰、专业的态度与用户沟通，并确保回应的准确性与实用性。""",
        #checkpointer=checkpointer,
        middleware=[
            SummarizationMiddleware(
                model=model,
                # 触发条件：当对话达到1000 tokens时自动生成摘要
                trigger=[
                    ("tokens", 3000),
                    ("messages", 12)
                ],
                # 摘要后保留最近6条消息
                keep=("messages", 6),
                # 自定义摘要提示词 - 必须包含{messages}占位符
                summary_prompt=
                """
                请将以下对话摘要为结构化上下文，供后续助手继续服务用户使用。

                请重点保留：
                1. 用户身份、背景、长期偏好、禁忌或习惯
                2. 用户当前正在推进的任务、目标和上下文
                3. 已经确认的结论、决定、约束条件
                4. 未完成事项、下一步行动
                5. 关键实体：人名、公司、订单号、时间、地点、金额、产品名等
                6. 工具调用或查询结果中的最终结论

                请删除：
                1. 寒暄
                2. 重复内容
                3. 无长期价值的闲聊
                4. 已被后续内容推翻的信息

                对话内容：
                {messages}

                请用简洁、条目化的中文输出摘要。
                """
                ,
            )
        ]
    )

    agent_executor = AgentExecutor(agent=service_agent, tools=tools)

    return agent_executor


if __name__ == "__main__":
    with get_checkpointer() as checkpointer:
        agent = create_chat_agent(checkpointer)

        # result = agent.invoke(
        #     {"messages": [{"role": "user", "content": "我叫张三，你作为助手，后面回答问题请先称呼我：你好 张三，然后再具体回答问题"}]},
        #     config={"configurable": {"thread_id": "test1"}}
        # )

        result = agent.invoke(
            {"messages": [{"role": "user", "content": "今年新发布的大模型有哪些？"}]},#中国的首都是哪个城市？
            config={"configurable": {"thread_id": "test2"}}
        )
        print(f"the result is:{result}")