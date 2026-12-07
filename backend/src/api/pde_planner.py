"""项目级 Multi-Step AI 规划器 REST 接口（009a1）：SSE 流式推送规划步骤与草案。"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from src.api.deps import require_writable
from src.schemas.auth import AuthContext
from src.schemas.pde_planner import AiModulePlanRequest
from src.services.pde_planner_service import PdePlannerService

# 嵌套挂载到 pde.router（/api/v1/pde），
# 实际生效路径为 POST /api/v1/pde/projects/{project_id}/ai-plan-module。
router = APIRouter(prefix="/projects/{project_id}", tags=["pde-ai-planner"])


@router.post("/ai-plan-module")
async def ai_plan_module(
    project_id: str,
    body: AiModulePlanRequest,
    request: Request,
    _auth: AuthContext = Depends(require_writable),
) -> StreamingResponse:
    """SSE 流式推送业务模块规划草案；readonly 角色 403，规划阶段不写库。"""
    # 无 lifespan 的测试环境下 app.state 无 http_client，回落 None 走离线兜底
    service = PdePlannerService(getattr(request.app.state, "http_client", None))
    return StreamingResponse(
        service.stream_plan_module(body.prompt, project_id, body.module_slug),
        media_type="text/event-stream",
    )
