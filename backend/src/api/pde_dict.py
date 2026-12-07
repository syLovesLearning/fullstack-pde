"""项目级字典 REST 接口：GET 列表 / PUT 创建更新 / DELETE 删除（按项目隔离）。"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.deps import get_current_auth, require_writable
from src.repositories.pde_dict_repo import PdeDictRepo
from src.schemas.auth import AuthContext
from src.schemas.pde_dict import ProjectDictUpsert

# 相对前缀：本路由经 api/__init__.py 嵌套挂载到 pde.router（/api/v1/pde），
# 实际生效前缀为 /api/v1/pde/projects/{project_id}/dicts。
router = APIRouter(prefix="/projects/{project_id}/dicts", tags=["pde-dicts"])


def get_pde_dict_repo(request: Request) -> PdeDictRepo:
    """局部依赖：从 app.state.pg_pool 构造并缓存字典仓库（不改动 deps.py）。"""
    repo = getattr(request.app.state, "pde_dict_repo", None)
    if repo is None:
        repo = PdeDictRepo(request.app.state.pg_pool)
        request.app.state.pde_dict_repo = repo
    return repo


@router.get("")
async def list_dicts(
    project_id: UUID,
    _auth: AuthContext = Depends(get_current_auth),
    repo: PdeDictRepo = Depends(get_pde_dict_repo),
) -> list[dict[str, Any]]:
    """返回项目下全部字典（含 options），供前端字段绑定 dictCode。"""
    return await repo.list_dicts(project_id)


@router.put("/{dict_code}")
async def upsert_dict(
    project_id: UUID,
    dict_code: str,
    body: ProjectDictUpsert,
    auth: AuthContext = Depends(require_writable),
    repo: PdeDictRepo = Depends(get_pde_dict_repo),
) -> dict[str, Any]:
    """创建或更新项目字典，返回最新字典对象。"""
    return await repo.upsert_dict(
        project_id,
        dict_code,
        body.dict_name,
        body.description,
        [option.model_dump() for option in body.options],
        auth.user_id,
    )


@router.delete("/{dict_code}")
async def delete_dict(
    project_id: UUID,
    dict_code: str,
    _auth: AuthContext = Depends(require_writable),
    repo: PdeDictRepo = Depends(get_pde_dict_repo),
) -> dict[str, bool]:
    """删除项目字典；不存在返回 404。"""
    ok = await repo.delete_dict(project_id, dict_code)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="字典不存在")
    return {"deleted": True}
