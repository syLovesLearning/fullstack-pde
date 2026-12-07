"""API 路由包：聚合各模块路由；002c 项目字典路由在此挂载。"""

from src.api import auth, pde, pde_dict

# 002c：将项目字典路由嵌套进 pde 路由树（实际前缀 /api/v1/pde/projects/{project_id}/dicts），
# main.py 的 include_router(pde.router) 无需感知本次新增。
pde.router.include_router(pde_dict.router)

__all__ = ["auth", "pde", "pde_dict"]
