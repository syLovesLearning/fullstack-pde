"""API 路由包：聚合各模块路由；002c 项目字典、004a SQL 表模型、008a1 反向同步与 009a1 AI 规划器路由在此挂载。"""

from src.api import auth, pde, pde_dict, pde_model, pde_planner, pde_reverse_sync

# 002c：将项目字典路由嵌套进 pde 路由树（实际前缀 /api/v1/pde/projects/{project_id}/dicts），
# 004a：将 SQL 表模型路由嵌套进 pde 路由树（实际前缀 /api/v1/pde/projects/{project_id}/models），
# 008a1：将反向同步路由嵌套进 pde 路由树（实际路径 POST /api/v1/pde/reverse-sync-from-local），
# 009a1：将 AI 规划器路由嵌套进 pde 路由树（实际路径 POST /api/v1/pde/projects/{project_id}/ai-plan-module），
# main.py 的 include_router(pde.router) 无需感知本次新增。
pde.router.include_router(pde_dict.router)
pde.router.include_router(pde_model.router)
pde.router.include_router(pde_reverse_sync.router)
pde.router.include_router(pde_planner.router)

__all__ = ["auth", "pde", "pde_dict", "pde_model", "pde_planner", "pde_reverse_sync"]
