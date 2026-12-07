"""PDE 项目 SQL 表结构与关系 REST 接口：GET 读回 / PUT 全量保存。"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from src.api.deps import get_current_auth, require_writable
from src.repositories.pde_model_repo import PdeModelRepo
from src.schemas.auth import AuthContext
from src.schemas.pde_model import ProjectSqlModelsUpsert

# 相对前缀：本路由经 api/__init__.py 嵌套挂载到 pde.router（/api/v1/pde），
# 实际生效前缀为 /api/v1/pde/projects/{project_id}/models。
router = APIRouter(prefix="/projects/{project_id}/models", tags=["pde-models"])


def get_pde_model_repo(request: Request) -> PdeModelRepo:
    """局部依赖：从 app.state.pg_pool 构造并缓存模型仓库（不改动 deps.py）。"""
    repo = getattr(request.app.state, "pde_model_repo", None)
    if repo is None:
        repo = PdeModelRepo(request.app.state.pg_pool)
        request.app.state.pde_model_repo = repo
    return repo


@router.get("")
async def get_models(
    project_id: UUID,
    _auth: AuthContext = Depends(get_current_auth),
    repo: PdeModelRepo = Depends(get_pde_model_repo),
) -> dict[str, Any]:
    """返回项目 SQL 表库与关系；无记录时返回空列表结构。"""
    return await repo.get_models(project_id)


@router.put("")
async def upsert_models(
    project_id: UUID,
    body: ProjectSqlModelsUpsert,
    auth: AuthContext = Depends(require_writable),
    repo: PdeModelRepo = Depends(get_pde_model_repo),
) -> dict[str, Any]:
    """全量保存项目全部表与关系，返回最新对象。"""
    return await repo.upsert_models(
        project_id,
        [table.model_dump() for table in body.tables],
        [relation.model_dump() for relation in body.relations],
        auth.user_id,
    )
