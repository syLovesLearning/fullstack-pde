-- ============================================================================
-- scripts/init_db.sql
-- Fullstack PDE Studio PostgreSQL 核心建表脚本（单库精简版，无 ORM / 无 pgvector）
-- 覆盖：用户鉴权 (users) + PDE 项目/页面树/历史版本快照持久化
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ----------------------------------------------------------------------------
-- 1. 用户鉴权表 (Auth)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'user'
                    CHECK (role IN ('admin', 'user', 'readonly')),
    groups          TEXT[] NOT NULL DEFAULT ARRAY['public'],
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 2. PDE 项目表 (Projects)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS pde_projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code    TEXT NOT NULL UNIQUE,
    name            TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    owner_id        UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pde_projects_updated
    ON pde_projects (updated_at DESC);

-- ----------------------------------------------------------------------------
-- 3. PDE 页面契约表 (Pages · JSONB 持久化)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS pde_pages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
    page_id         TEXT NOT NULL,
    parent_page_id  TEXT,
    page_name       TEXT NOT NULL,
    page_kind       TEXT NOT NULL DEFAULT 'admin'
                    CHECK (page_kind IN ('admin', 'form', 'flow', 'screen')),
    route_path      TEXT NOT NULL DEFAULT '/',
    version         TEXT NOT NULL DEFAULT '1.0.0',
    prd_summary     TEXT NOT NULL DEFAULT '',
    schema_json     JSONB NOT NULL,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, page_id)
);

CREATE INDEX IF NOT EXISTS idx_pde_pages_project_sort
    ON pde_pages (project_id, sort_order ASC, created_at ASC);

-- ----------------------------------------------------------------------------
-- 4. PDE 页面版本快照表 (Page Version Snapshots)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS pde_page_versions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
    page_id         TEXT NOT NULL,
    version         TEXT NOT NULL,
    note            TEXT NOT NULL DEFAULT '',
    schema_json     JSONB NOT NULL,
    created_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pde_page_versions_lookup
    ON pde_page_versions (project_id, page_id, created_at DESC);

-- ----------------------------------------------------------------------------
-- 5. PDE 项目级字典表 (Project Dicts · 按项目隔离的字典注册表)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS pde_project_dicts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
    dict_code   TEXT NOT NULL,
    dict_name   TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    options_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, dict_code)
);

-- ----------------------------------------------------------------------------
-- 6. PDE 项目 SQL 表结构与关系表 (SQL Models · 项目级单行覆盖式存储)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS pde_sql_models (
    project_id     UUID PRIMARY KEY REFERENCES pde_projects(id) ON DELETE CASCADE,
    tables_json    JSONB NOT NULL DEFAULT '[]'::jsonb,
    relations_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_by     UUID REFERENCES users(id) ON DELETE SET NULL,
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
