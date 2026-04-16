
## SQLModel

### 如何防止出现meta重复导入错误
SQLModel metadata 重复注册问题的本质
问题根因通常不是 import 次数多，而是模型类定义被重复执行。
Python 对模块的缓存是按“模块名”而不是简单按文件路径唯一识别的。
所以同一个文件如果以不同导入路径出现，可能被当作不同模块加载两次。
SQLModel 模型类在定义时，会把底层 Table 注册到对应的 MetaData（通常是 SQLModel.metadata）中。
如果同一张表在同一个 metadata 中被重复定义，就会报错。
因此要保证：
导入路径统一
模型定义唯一
模型注册时机集中且可控
create_all() 只在统一位置调用
from ... import ... 本身不是问题；
只有当它导致模块重新执行、类重新创建时，才会触发 metadata 重复注册。

### 如何启动pydantic的有效性验证

使用这种结构：
```python
class UserBase(SQLModel):
    name: str = Field(max_length=10)

class User(UserBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
```
然后测试 UserBase(...) 或 UserBase.model_validate(...)。
