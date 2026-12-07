"""项目级字典表数据仓库（显式异步 SQL，无 ORM）。"""

from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

_COLS = (
    "id, project_id, dict_code, dict_name, description, "
    "options_json, updated_by, updated_at"
)


class PdeDictRepo:
    """pde_project_dicts 读写仓库：按项目隔离，dict_code 项目内唯一。"""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self._pool = pool

    async def list_dicts(self, project_id: UUID) -> list[dict[str, Any]]:
        sql = f"""
            SELECT {_COLS}
            FROM pde_project_dicts
            WHERE project_id = %s
            ORDER BY dict_code ASC;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id,))
                return [self._serialize(row) for row in await cur.fetchall()]

    async def upsert_dict(
        self,
        project_id: UUID,
        dict_code: str,
        dict_name: str,
        description: str,
        options_json: list[dict[str, Any]],
        user_id: UUID,
    ) -> dict[str, Any]:
        sql = f"""
            INSERT INTO pde_project_dicts
                (project_id, dict_code, dict_name, description, options_json, updated_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (project_id, dict_code) DO UPDATE
            SET dict_name = EXCLUDED.dict_name,
                description = EXCLUDED.description,
                options_json = EXCLUDED.options_json,
                updated_by = EXCLUDED.updated_by,
                updated_at = NOW()
            RETURNING {_COLS};
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    sql,
                    (project_id, dict_code, dict_name, description, Jsonb(options_json), user_id),
                )
                row = await cur.fetchone()
                assert row is not None
                return self._serialize(row)

    async def delete_dict(self, project_id: UUID, dict_code: str) -> bool:
        sql = """
            DELETE FROM pde_project_dicts
            WHERE project_id = %s AND dict_code = %s
            RETURNING id;
        """
        async with self._pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, (project_id, dict_code))
                return (await cur.fetchone()) is not None

    @staticmethod
    def _serialize(row: Any) -> dict[str, Any]:
        """对外统一暴露 options 字段（DB 列名为 options_json）。"""
        data = dict(row)
        data["options"] = data.pop("options_json")
        return data
