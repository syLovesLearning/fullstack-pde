"""PDE 业务编排服务：默认演示项目自动初始化、页面持久化与版本快照回滚。"""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from src.repositories.pde_repo import PdeRepo
from src.schemas.pde import PdePageUpsert, PdeProjectCreate, PdeProjectUpdate, PdeVersionCreate
from src.services.pde_seed import build_default_pages


class PdeService:
    def __init__(self, repo: PdeRepo) -> None:
        self._repo = repo

    async def list_projects(self, user_id: UUID) -> list[dict[str, Any]]:
        projects = await self._repo.list_projects()
        if projects:
            return projects
        await self.create_project(
            PdeProjectCreate(
                name="PDE 原型演示套件",
                project_code="proj_pde_demo",
                description="默认初始化的四类页面示例（中后台列表、表单子页、审批流程、监控大屏）",
                seed_default_pages=True,
            ),
            user_id,
        )
        return await self._repo.list_projects()

    async def create_project(self, body: PdeProjectCreate, user_id: UUID) -> dict[str, Any]:
        code = (body.project_code or f"proj_{datetime.now(timezone.utc).strftime('%m%d%H%M%S')}").strip()
        project = await self._repo.create_project(code, body.name.strip(), body.description.strip(), user_id)
        if body.seed_default_pages:
            for idx, page in enumerate(build_default_pages(code)):
                meta = page["meta"]
                await self._repo.upsert_page(
                    project_id=project["id"],
                    page_id=meta["pageId"],
                    parent_page_id=meta.get("parentPageId"),
                    page_name=meta["pageName"],
                    page_kind=meta["pageKind"],
                    route_path=meta["routePath"],
                    version=meta["version"],
                    prd_summary=meta.get("prdSummary", ""),
                    schema_json=page,
                    sort_order=idx * 10,
                    user_id=user_id,
                )
        project["page_count"] = 4 if body.seed_default_pages else 0
        return project

    async def update_project(self, project_id: UUID, body: PdeProjectUpdate) -> dict[str, Any] | None:
        return await self._repo.update_project(project_id, body.name.strip(), body.description.strip())

    async def delete_project(self, project_id: UUID) -> bool:
        return await self._repo.delete_project(project_id)

    async def list_pages(self, project_id: UUID) -> list[dict[str, Any]]:
        return await self._repo.list_pages(project_id)

    async def upsert_page(
        self, project_id: UUID, page_id: str | None, body: PdePageUpsert, user_id: UUID
    ) -> dict[str, Any]:
        schema = dict(body.schema_json)
        meta = dict(schema.get("meta") or {})
        final_page_id = (page_id or body.page_id or meta.get("pageId") or f"page_{int(datetime.now(timezone.utc).timestamp())}").strip()
        meta["pageId"] = final_page_id
        meta["parentPageId"] = body.parent_page_id
        meta["pageName"] = body.page_name
        meta["pageKind"] = body.page_kind
        meta["routePath"] = body.route_path
        meta["version"] = body.version
        meta["prdSummary"] = body.prd_summary
        schema["meta"] = meta
        return await self._repo.upsert_page(
            project_id=project_id,
            page_id=final_page_id,
            parent_page_id=body.parent_page_id,
            page_name=body.page_name,
            page_kind=body.page_kind,
            route_path=body.route_path,
            version=body.version,
            prd_summary=body.prd_summary,
            schema_json=schema,
            sort_order=body.sort_order,
            user_id=user_id,
        )

    async def delete_page(self, project_id: UUID, page_id: str) -> bool:
        return await self._repo.delete_page(project_id, page_id)

    async def list_versions(self, project_id: UUID, page_id: str) -> list[dict[str, Any]]:
        return await self._repo.list_versions(project_id, page_id)

    async def create_version(
        self, project_id: UUID, page_id: str, body: PdeVersionCreate, user_id: UUID
    ) -> dict[str, Any] | None:
        page = await self._repo.get_page(project_id, page_id)
        if page is None:
            return None
        ver = (body.version or page["version"]).strip()
        return await self._repo.create_version(project_id, page_id, ver, body.note.strip(), page["schema_json"], user_id)

    async def rollback_version(
        self, project_id: UUID, page_id: str, version_id: UUID, user_id: UUID
    ) -> dict[str, Any] | None:
        snap = await self._repo.get_version(project_id, page_id, version_id)
        if snap is None:
            return None
        schema = snap["schema_json"]
        meta = schema.get("meta") or {}
        return await self._repo.upsert_page(
            project_id=project_id,
            page_id=page_id,
            parent_page_id=meta.get("parentPageId"),
            page_name=meta.get("pageName", page_id),
            page_kind=meta.get("pageKind", "admin"),
            route_path=meta.get("routePath", "/"),
            version=snap["version"],
            prd_summary=meta.get("prdSummary", ""),
            schema_json=schema,
            sort_order=0,
            user_id=user_id,
        )
