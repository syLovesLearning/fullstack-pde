"""项目级字典表请求模型（一处维护、全项目联动）。"""

from typing import Literal

from pydantic import BaseModel, Field


class DictOptionItem(BaseModel):
    """字典选项：值 / 展示名 / 标签色。"""

    value: str
    label: str
    color: Literal["blue", "green", "amber", "red", "gray"] = "blue"


class ProjectDictUpsert(BaseModel):
    """创建 / 更新项目字典的请求体（dict_code 由路由路径指定）。"""

    dict_name: str = Field(min_length=1, max_length=120)
    description: str = ""
    options: list[DictOptionItem] = Field(default_factory=list)
