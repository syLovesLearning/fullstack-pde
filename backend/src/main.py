"""FastAPI 应用入口：通过 lifespan 托管单库 PostgreSQL / HTTPX 连接池与全局异常日志。"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api import auth, pde
from src.config import settings
from src.infra.http_client import close_http_client, create_http_client
from src.infra.postgres import close_pg_pool, create_pg_pool
from src.repositories.pde_repo import PdeRepo

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("fullstack_pde")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if settings.env != "dev" and settings.jwt_secret == "dev-secret-change-in-production":
        raise RuntimeError("生产环境必须配置专用 JWT_SECRET（当前仍为开发默认值），拒绝启动")
    if not settings.pg_dsn:
        raise RuntimeError("缺少 PG_DSN 配置，请检查 backend/.env")
    app.state.pg_pool = await create_pg_pool(settings.pg_dsn)
    app.state.pde_repo = PdeRepo(app.state.pg_pool)
    await app.state.pde_repo.ensure_initialized()
    app.state.http_client = create_http_client()
    try:
        yield
    finally:
        await close_http_client(app.state.http_client)
        await close_pg_pool(app.state.pg_pool)


app = FastAPI(title="Fullstack PDE Studio API", version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:
        logger.exception("Unhandled 500 on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})


app.include_router(auth.router)
app.include_router(pde.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
