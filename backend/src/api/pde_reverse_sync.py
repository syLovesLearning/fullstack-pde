"""Code-to-Schema 反向同步 REST 接口（008a1）：只读扫描本地工程，绝不修改目标目录。"""

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.deps import require_writable
from src.schemas.auth import AuthContext
from src.schemas.pde_reverse_sync import ReverseSyncRequest, ReverseSyncResponse
from src.services.pde_reverse_sync_service import scan_local_workspace

# 相对前缀为空：本路由经 api/__init__.py 嵌套挂载到 pde.router（/api/v1/pde），
# 实际生效路径为 POST /api/v1/pde/reverse-sync-from-local。
router = APIRouter(tags=["pde-reverse-sync"])


@router.post("/reverse-sync-from-local")
async def reverse_sync_from_local(
    body: ReverseSyncRequest,
    _auth: AuthContext = Depends(require_writable),
) -> ReverseSyncResponse:
    """只读扫描本地工程并返回 Schema / Hook 清单；目录不存在返回 400，readonly 角色 403。"""
    try:
        return scan_local_workspace(body.target_dir)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
