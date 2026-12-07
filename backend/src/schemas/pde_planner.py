"""项目级 Multi-Step AI 规划器请求与草案模型（009a1）。"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class AiModulePlanRequest(BaseModel):
    """一句话生成完整业务模块的规划请求体（规划阶段不落库）。"""

    prompt: str = Field(min_length=2, max_length=2000, description="一句话业务需求描述")
    module_slug: str | None = Field(default=None, description="可选模块英文标识，缺省由 prompt 推导")


class AiModulePlanBundle(BaseModel):
    """完整业务模块规划草案：表 / 关系 / 字典 / 页面一体化产出。

    仅作为前端确认弹窗的数据源，由用户勾选后按需落库（002c 字典 / 004a 表关系 / 页面保存）。
    """

    module_name: str
    summary: str
    source: Literal["llm", "fallback"]
    tables: list[dict[str, Any]] = Field(default_factory=list)
    relations: list[dict[str, Any]] = Field(default_factory=list)
    dicts: list[dict[str, Any]] = Field(default_factory=list)
    pages: list[dict[str, Any]] = Field(default_factory=list)
