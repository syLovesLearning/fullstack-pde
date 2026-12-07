"""PDE 项目 SQL 表结构与关系请求模型（多表建模 + 1:N / N:1 / 1:1 关联）。"""

from typing import Literal

from pydantic import BaseModel, Field


class SqlColumnDef(BaseModel):
    """SQL 表字段定义：业务键 / 展示名 / SQL 类型 / 领域类型 / UI 组件。"""

    key: str
    label: str
    sql_type: str = "VARCHAR(64)"
    field_type: str = "string"
    ui_component: str = "input"
    required: bool = False
    is_pk: bool = False


class SqlTableDef(BaseModel):
    """SQL 表结构定义：表名 / 标题 / 字段列表。"""

    table_name: str
    table_title: str = ""
    columns: list[SqlColumnDef] = Field(default_factory=list)


class SqlRelationDef(BaseModel):
    """表关系定义：source / target 表字段与关系类型（1:N / N:1 / 1:1）。"""

    id: str
    source_table: str
    target_table: str
    relation_type: Literal["1:N", "N:1", "1:1"]
    source_field: str
    target_field: str = "id"
    display_field: str = ""


class ProjectSqlModelsUpsert(BaseModel):
    """全量保存项目 SQL 表库与关系的请求体（覆盖式 upsert）。"""

    tables: list[SqlTableDef] = Field(default_factory=list)
    relations: list[SqlRelationDef] = Field(default_factory=list)
