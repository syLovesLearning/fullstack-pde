"""Code-to-Schema 反向同步请求模型（008a1）：只读扫描本地工程的 Schema 与手写 Hook 清单。"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ReverseSyncRequest(BaseModel):
    """反向同步扫描请求体：目标本地工程根目录（支持 ~ 与相对路径）。"""

    target_dir: str = Field(min_length=1)


class HookItem(BaseModel):
    """手写 Hook 条目：前端 `*.logic.ts` 或后端 `*_service.py` 中的自定义钩子函数。"""

    name: str
    source_file: str
    kind: Literal["frontend", "backend"]
    signature: str = ""


class ScannedSchemaItem(BaseModel):
    """扫描到的页面 Schema：含 `meta.pageId` 的 `*.schema.json` 解析结果。"""

    page_id: str
    page_name: str
    source_file: str
    schema_json: dict[str, Any]


class ReverseSyncResponse(BaseModel):
    """反向同步扫描响应：目标根目录 + Hook 清单 + Schema 清单 + 非致命告警。"""

    target_root: str
    hooks: list[HookItem] = Field(default_factory=list)
    schemas: list[ScannedSchemaItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
