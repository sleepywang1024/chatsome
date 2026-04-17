from tavily import TavilyClient
from langchain.tools import tool
from app.config import settings

tavily_client = TavilyClient(settings.tavily_api_key)

@tool
def web_search(query: str) -> str:
    """
    使用 Tavily 进行网络搜索并返回搜索结果。
    
    参数:
        query (str): 搜索查询字符串
        
    返回:
        str: 搜索结果的字符串表示
    """
    try:
        response = tavily_client.search(query, search_depth="advanced", max_results=5)
        results = response.get("results", [])
        
        if not results:
            return "未找到相关搜索结果。"
        
        # 格式化搜索结果
        formatted_results = []
        for result in results:
            title = result.get("title", "无标题")
            url = result.get("url", "")
            content = result.get("content", "")
            formatted_results.append(f"标题: {title}\n链接: {url}\n内容: {content}\n")
        
        return "\n".join(formatted_results)
    except Exception as e:
        return f"搜索过程中发生错误: {str(e)}"

tools = [web_search]