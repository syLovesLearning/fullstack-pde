"""FastAPI 依赖注入装配与 JWT 鉴权。"""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from src.config import settings
from src.repositories.pde_repo import PdeRepo
from src.repositories.user_repo import UserRepo
from src.schemas.auth import AuthContext
from src.services.pde_ai_service import PdeAiService
from src.services.pde_service import PdeService

_bearer = HTTPBearer(auto_error=False)


def create_access_token(auth: AuthContext) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(auth.user_id),
        "username": auth.username,
        "role": auth.role,
        "groups": auth.groups,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def get_user_repo(request: Request) -> UserRepo:
    return UserRepo(request.app.state.pg_pool)


def get_pde_repo(request: Request) -> PdeRepo:
    repo = getattr(request.app.state, "pde_repo", None)
    if repo is None:
        repo = PdeRepo(request.app.state.pg_pool)
        request.app.state.pde_repo = repo
    return repo


def get_pde_service(repo: PdeRepo = Depends(get_pde_repo)) -> PdeService:
    return PdeService(repo)


def get_pde_ai_service(request: Request) -> PdeAiService:
    return PdeAiService(request.app.state.http_client)


async def get_current_auth(
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AuthContext:
    if cred is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Bearer token")
    try:
        payload = jwt.decode(cred.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return AuthContext(
            user_id=UUID(payload["sub"]),
            username=payload["username"],
            role=payload.get("role", "user"),
            groups=payload.get("groups", ["public"]),
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc


def require_writable(auth: AuthContext = Depends(get_current_auth)) -> AuthContext:
    if auth.role == "readonly":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="只读角色不允许修改数据")
    return auth
