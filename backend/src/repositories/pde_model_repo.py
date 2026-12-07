"""PDE 项目 SQL 表结构仓库（显式异步 SQL，无 ORM）。"""

from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

_COLS = "project_id, tables_json, relations_json, updated_by, updated_at"


class PdeModelRepo:
    """pde_sql_models 读写仓库：项目级单行覆盖式存储（project_id 为主键）。"""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self._pool = pool

    async def get_models(self, project_id: UUID) -> dict[str, Any]:
        sql = f"""
            SELECT {_COLS}
            FROM pde_sql_models
            WHERE project_id = %s;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id,))
                row = await cur.fetchone()
                if row is None:
                    return {"project_id": str(project_id), "tables": [], "relations": []}
                return self._serialize(row)

    async def upsert_models(
        self,
        project_id: UUID,
        tables: list[dict[str, Any]],
        relations: list[dict[str, Any]],
        user_id: UUID,
    ) -> dict[str, Any]:
        sql = f"""
            INSERT INTO pde_sql_models
                (project_id, tables_json, relations_json, updated_by)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (project_id) DO UPDATE
            SET tables_json = EXCLUDED.tables_json,
                relations_json = EXCLUDED.relations_json,
                updated_by = EXCLUDED.updated_by,
                updated_at = NOW()
            RETURNING {_COLS};
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    sql,
                    (project_id, Jsonb(tables), Jsonb(relations), user_id),
                )
                row = await cur.fetchone()
                assert row is not None
                return self._serialize(row)

    @staticmethod
    def _serialize(row: Any) -> dict[str, Any]:
        """对外统一暴露 tables / relations 字段（DB 列名为 *_json）。"""
        data = dict(row)
        data["project_id"] = str(data["project_id"])
        data["tables"] = data.pop("tables_json")
        data["relations"] = data.pop("relations_json")
        return data
