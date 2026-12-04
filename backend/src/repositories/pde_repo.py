"""PDE 项目、页面契约与历史版本快照数据仓库（显式异步 SQL，无 ORM）。"""

from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool


class PdeRepo:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self._pool = pool
        self._initialized = False

    async def ensure_initialized(self) -> None:
        if self._initialized:
            return
        ddl = """
            CREATE TABLE IF NOT EXISTS pde_projects (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                owner_id UUID REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS pde_pages (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
                page_id TEXT NOT NULL,
                parent_page_id TEXT,
                page_name TEXT NOT NULL,
                page_kind TEXT NOT NULL DEFAULT 'admin',
                route_path TEXT NOT NULL DEFAULT '/',
                version TEXT NOT NULL DEFAULT '1.0.0',
                prd_summary TEXT NOT NULL DEFAULT '',
                schema_json JSONB NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_by UUID REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE (project_id, page_id)
            );
            CREATE TABLE IF NOT EXISTS pde_page_versions (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
                page_id TEXT NOT NULL,
                version TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                schema_json JSONB NOT NULL,
                created_by UUID REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(ddl)
        self._initialized = True

    async def list_projects(self) -> list[dict[str, Any]]:
        sql = """
            SELECT p.id, p.project_code, p.name, p.description, p.owner_id,
                   p.created_at, p.updated_at, COUNT(pg.id)::int AS page_count
            FROM pde_projects p
            LEFT JOIN pde_pages pg ON pg.project_id = p.id
            GROUP BY p.id
            ORDER BY p.updated_at DESC, p.created_at DESC;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql)
                return [dict(r) for r in await cur.fetchall()]

    async def get_project(self, project_id: UUID) -> dict[str, Any] | None:
        sql = """
            SELECT id, project_code, name, description, owner_id, created_at, updated_at
            FROM pde_projects WHERE id = %s;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id,))
                row = await cur.fetchone()
                return dict(row) if row else None

    async def create_project(
        self, project_code: str, name: str, description: str, owner_id: UUID | None
    ) -> dict[str, Any]:
        sql = """
            INSERT INTO pde_projects (project_code, name, description, owner_id)
            VALUES (%s, %s, %s, %s)
            RETURNING id, project_code, name, description, owner_id, created_at, updated_at;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_code, name, description, owner_id))
                row = await cur.fetchone()
                assert row is not None
                return dict(row)

    async def update_project(self, project_id: UUID, name: str, description: str) -> dict[str, Any] | None:
        sql = """
            UPDATE pde_projects
            SET name = %s, description = %s, updated_at = NOW()
            WHERE id = %s
            RETURNING id, project_code, name, description, owner_id, created_at, updated_at;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (name, description, project_id))
                row = await cur.fetchone()
                return dict(row) if row else None

    async def delete_project(self, project_id: UUID) -> bool:
        sql = "DELETE FROM pde_projects WHERE id = %s RETURNING id;"
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id,))
                return (await cur.fetchone()) is not None

    async def list_pages(self, project_id: UUID) -> list[dict[str, Any]]:
        sql = """
            SELECT id, project_id, page_id, parent_page_id, page_name, page_kind,
                   route_path, version, prd_summary, schema_json, sort_order, created_at, updated_at
            FROM pde_pages
            WHERE project_id = %s
            ORDER BY sort_order ASC, created_at ASC;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id,))
                return [dict(r) for r in await cur.fetchall()]

    async def get_page(self, project_id: UUID, page_id: str) -> dict[str, Any] | None:
        sql = """
            SELECT id, project_id, page_id, parent_page_id, page_name, page_kind,
                   route_path, version, prd_summary, schema_json, sort_order, created_at, updated_at
            FROM pde_pages
            WHERE project_id = %s AND page_id = %s;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id, page_id))
                row = await cur.fetchone()
                return dict(row) if row else None

    async def upsert_page(
        self,
        project_id: UUID,
        page_id: str,
        parent_page_id: str | None,
        page_name: str,
        page_kind: str,
        route_path: str,
        version: str,
        prd_summary: str,
        schema_json: dict[str, Any],
        sort_order: int,
        user_id: UUID | None,
    ) -> dict[str, Any]:
        sql = """
            INSERT INTO pde_pages (
                project_id, page_id, parent_page_id, page_name, page_kind,
                route_path, version, prd_summary, schema_json, sort_order, created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (project_id, page_id) DO UPDATE
              SET parent_page_id = EXCLUDED.parent_page_id,
                  page_name = EXCLUDED.page_name,
                  page_kind = EXCLUDED.page_kind,
                  route_path = EXCLUDED.route_path,
                  version = EXCLUDED.version,
                  prd_summary = EXCLUDED.prd_summary,
                  schema_json = EXCLUDED.schema_json,
                  sort_order = EXCLUDED.sort_order,
                  updated_at = NOW()
            RETURNING id, project_id, page_id, parent_page_id, page_name, page_kind,
                      route_path, version, prd_summary, schema_json, sort_order, created_at, updated_at;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    sql,
                    (
                        project_id, page_id, parent_page_id, page_name, page_kind,
                        route_path, version, prd_summary, Jsonb(schema_json), sort_order, user_id,
                    ),
                )
                row = await cur.fetchone()
                await cur.execute("UPDATE pde_projects SET updated_at = NOW() WHERE id = %s;", (project_id,))
                assert row is not None
                return dict(row)

    async def delete_page(self, project_id: UUID, page_id: str) -> bool:
        sql = "DELETE FROM pde_pages WHERE project_id = %s AND page_id = %s RETURNING id;"
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE pde_pages SET parent_page_id = NULL WHERE project_id = %s AND parent_page_id = %s;",
                    (project_id, page_id),
                )
                await cur.execute(sql, (project_id, page_id))
                return (await cur.fetchone()) is not None

    async def list_versions(self, project_id: UUID, page_id: str) -> list[dict[str, Any]]:
        sql = """
            SELECT id, project_id, page_id, version, note, schema_json, created_by, created_at
            FROM pde_page_versions
            WHERE project_id = %s AND page_id = %s
            ORDER BY created_at DESC
            LIMIT 30;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id, page_id))
                return [dict(r) for r in await cur.fetchall()]

    async def get_version(self, project_id: UUID, page_id: str, version_id: UUID) -> dict[str, Any] | None:
        sql = """
            SELECT id, project_id, page_id, version, note, schema_json, created_by, created_at
            FROM pde_page_versions
            WHERE project_id = %s AND page_id = %s AND id = %s;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id, page_id, version_id))
                row = await cur.fetchone()
                return dict(row) if row else None

    async def create_version(
        self, project_id: UUID, page_id: str, version: str, note: str, schema_json: dict[str, Any], user_id: UUID | None
    ) -> dict[str, Any]:
        sql = """
            INSERT INTO pde_page_versions (project_id, page_id, version, note, schema_json, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, project_id, page_id, version, note, schema_json, created_by, created_at;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id, page_id, version, note, Jsonb(schema_json), user_id))
                row = await cur.fetchone()
                assert row is not None
                return dict(row)
