## 26-04-21
- 多模态支持
- RAG支持
- 搜索支持 前端增加标签选项
- bugfix 自动摘要输出 流式返回给了前端
- 删除 knowledge.md

## 26-04-20
- session 续约功能    ok--没验证
- 数据库服务重构，能否组织到一个class下
- 前端访问后端接口重构，能否组织到一个class下
- 
- 系统参数重构，所有参数统一管理，放到.env  ok
- 后端结构重构，更友好支持oAuth2认证       ok
- 前端页面重构，router & state 管理     ok  

## 26-04-09
- 保留 LLM 会话状态 checkpointer       OK
- 流式输出                            OK
- 保留5轮沟通，超出summary             OK
- 支持 web 搜索工具                   OK
- 支持环境控制（删除聊天）
  - 手工删除        OK
  - 自然语言删除     ...........
- 认证&授权   ok
- 用户设置   ...........
- 完整前端页面
  - 能问答    ok
  - 能流式    ok
  - 对话列表   ok
- 使用说明 & 开源上传(gitee & github)
  - README.md    ok
  - 

- 技术重构
  - 生成 requirements.txt    ok
  - 使用Pydantic settings    ok
  - 提供.env.example         ok
  - todo(plan) 公用   ...........
  - delete 垃圾 test.ipynb    ok
  - 
