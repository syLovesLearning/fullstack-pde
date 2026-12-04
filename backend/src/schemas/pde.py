"""PDE 项目、页面契约、历史版本快照与 AI Ops 请求模型。"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

PageKind = Literal["admin", "form", "flow", "screen"]

ALLOWED_PDE_OPS = {
    "add_field",
    "batch_add_fields",
    "update_field",
    "update_field_events",
    "update_button_action",
    "remove_field",
    "add_block",
    "update_block_layout",
    "unbind_field",
    "remove_block",
    "add_button",
    "remove_button",
    "flow_op",
    "update_meta",
    "create_subpage",
    "sync_from_parent",
}


class PdeProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    project_code: str | None = Field(default=None, max_length=80)
    description: str = ""
    seed_default_pages: bool = True


class PdeProjectUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""


class PdePageUpsert(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    page_id: str | None = Field(default=None, max_length=80)
    parent_page_id: str | None = None
    page_name: str = Field(min_length=1, max_length=120)
    page_kind: PageKind = "admin"
    route_path: str = "/page"
    version: str = "1.0.0"
    prd_summary: str = ""
    schema_json: dict[str, Any]
    sort_order: int = 0


class PdeVersionCreate(BaseModel):
    version: str | None = None
    note: str = ""


class PdeAiModifyRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    prompt: str = Field(min_length=1, max_length=2000)
    selected_id: str = ""
    focused_snippets: list[dict[str, Any]] = Field(default_factory=list)
    page_schema: dict[str, Any] = Field(alias="schema")


class PdeAiModifyResponse(BaseModel):
    mode: Literal["mutate", "query"]
    summary: str
    ops: list[dict[str, Any]] = Field(default_factory=list)
    source: Literal["llm", "fallback"]


class PdeFromImageRequest(BaseModel):
    image_base64: str = Field(min_length=20)
    prompt: str = ""
    parent_page_id: str | None = None
    vision_model: str | None = None


class PdeFromImageResponse(BaseModel):
    summary: str
    page_schema: dict[str, Any]
    source: Literal["llm", "fallback"]
