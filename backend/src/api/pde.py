"""PDE 项目、页面契约、历史版本快照与 AI Patch REST 接口。"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from src.api.deps import get_current_auth, get_pde_ai_service, get_pde_service, require_writable
from src.schemas.auth import AuthContext
from src.schemas.pde import (
    PdeAiModifyRequest,
    PdeAiModifyResponse,
    PdeFromImageRequest,
    PdeFromImageResponse,
    PdePageUpsert,
    PdeProjectCreate,
    PdeProjectUpdate,
    PdeVersionCreate,
)
from src.services.pde_ai_service import PdeAiService
from src.services.pde_service import PdeService

router = APIRouter(prefix="/api/v1/pde", tags=["pde"])


@router.get("/projects")
async def list_projects(
    auth: AuthContext = Depends(get_current_auth),
    svc: PdeService = Depends(get_pde_service),
) -> list[dict[str, Any]]:
    return await svc.list_projects(auth.user_id)


@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_project(
    body: PdeProjectCreate,
    auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, Any]:
    return await svc.create_project(body, auth.user_id)


@router.put("/projects/{project_id}")
async def update_project(
    project_id: UUID,
    body: PdeProjectUpdate,
    _auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, Any]:
    updated = await svc.update_project(project_id, body)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")
    return updated


@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: UUID,
    _auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, bool]:
    ok = await svc.delete_project(project_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")
    return {"deleted": True}


@router.get("/projects/{project_id}/pages")
async def list_pages(
    project_id: UUID,
    _auth: AuthContext = Depends(get_current_auth),
    svc: PdeService = Depends(get_pde_service),
) -> list[dict[str, Any]]:
    return await svc.list_pages(project_id)


@router.post("/projects/{project_id}/pages", status_code=status.HTTP_201_CREATED)
async def create_page(
    project_id: UUID,
    body: PdePageUpsert,
    auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, Any]:
    return await svc.upsert_page(project_id, body.page_id, body, auth.user_id)


@router.put("/projects/{project_id}/pages/{page_id}")
async def save_page(
    project_id: UUID,
    page_id: str,
    body: PdePageUpsert,
    auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, Any]:
    return await svc.upsert_page(project_id, page_id, body, auth.user_id)


@router.delete("/projects/{project_id}/pages/{page_id}")
async def delete_page(
    project_id: UUID,
    page_id: str,
    _auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, bool]:
    ok = await svc.delete_page(project_id, page_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="页面不存在")
    return {"deleted": True}


@router.get("/projects/{project_id}/pages/{page_id}/versions")
async def list_page_versions(
    project_id: UUID,
    page_id: str,
    _auth: AuthContext = Depends(get_current_auth),
    svc: PdeService = Depends(get_pde_service),
) -> list[dict[str, Any]]:
    return await svc.list_versions(project_id, page_id)


@router.post("/projects/{project_id}/pages/{page_id}/versions", status_code=status.HTTP_201_CREATED)
async def create_page_version(
    project_id: UUID,
    page_id: str,
    body: PdeVersionCreate,
    auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, Any]:
    snap = await svc.create_version(project_id, page_id, body, auth.user_id)
    if snap is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="页面不存在")
    return snap


@router.post("/projects/{project_id}/pages/{page_id}/versions/{version_id}/rollback")
async def rollback_page_version(
    project_id: UUID,
    page_id: str,
    version_id: UUID,
    auth: AuthContext = Depends(require_writable),
    svc: PdeService = Depends(get_pde_service),
) -> dict[str, Any]:
    restored = await svc.rollback_version(project_id, page_id, version_id, auth.user_id)
    if restored is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="历史快照不存在")
    return restored


@router.post("/projects/{project_id}/pages/{page_id}/ai-modify", response_model=PdeAiModifyResponse)
async def ai_modify_page(
    project_id: UUID,
    page_id: str,
    body: PdeAiModifyRequest,
    _auth: AuthContext = Depends(require_writable),
    ai_svc: PdeAiService = Depends(get_pde_ai_service),
) -> PdeAiModifyResponse:
    _ = (project_id, page_id)
    return await ai_svc.generate_ops(body.page_schema, body.prompt, body.selected_id, body.focused_snippets)


@router.post("/projects/{project_id}/pages/from-image", response_model=PdeFromImageResponse)
async def create_page_from_image(
    project_id: UUID,
    body: PdeFromImageRequest,
    _auth: AuthContext = Depends(require_writable),
    ai_svc: PdeAiService = Depends(get_pde_ai_service),
) -> PdeFromImageResponse:
    return await ai_svc.generate_page_from_image(
        image_base64=body.image_base64,
        prompt=body.prompt,
        project_code=str(project_id),
        parent_page_id=body.parent_page_id,
    )


@router.post("/projects/{project_id}/pages/from-image-stream")
async def stream_page_from_image(
    project_id: UUID,
    body: PdeFromImageRequest,
    _auth: AuthContext = Depends(require_writable),
    ai_svc: PdeAiService = Depends(get_pde_ai_service),
) -> StreamingResponse:
    return StreamingResponse(
        ai_svc.stream_page_from_image(
            image_base64=body.image_base64,
            prompt=body.prompt,
            project_code=str(project_id),
            parent_page_id=body.parent_page_id,
            vision_model=body.vision_model,
        ),
        media_type="text/event-stream",
    )


@router.post("/export-frontend-zip")
async def export_frontend_zip(
    body: dict[str, Any],
    _auth: AuthContext = Depends(get_current_auth),
) -> StreamingResponse:
    import io
    import zipfile

    files: dict[str, str] = body.get("files") or {}
    archive_name = str(body.get("archiveName") or "pde-frontend-scaffold.zip")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel_path, content in files.items():
            clean_path = str(rel_path).lstrip("/")
            zf.writestr(clean_path, str(content))
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{archive_name}"'},
    )


@router.post("/sync-to-local")
async def sync_to_local_workspace(
    body: dict[str, Any],
    _auth: AuthContext = Depends(require_writable),
) -> dict[str, Any]:
    import os
    import zipfile
    from datetime import datetime

    target_dir = str(body.get("targetDir") or "").strip()
    if not target_dir:
        raise HTTPException(status_code=400, detail="请填写目标本地工程目录")
    target_root = os.path.abspath(os.path.expanduser(target_dir))
    if not os.path.isdir(target_root):
        raise HTTPException(status_code=400, detail=f"目标目录不存在: {target_root}")

    safe_files: dict[str, str] = body.get("safeFiles") or {}
    logic_stubs: dict[str, str] = body.get("logicStubs") or {}
    save_backup_zip: bool = bool(body.get("saveBackupZip", True))

    updated: list[str] = []
    created_logic: list[str] = []
    skipped_logic: list[str] = []

    for rel_path, content in safe_files.items():
        clean_rel = str(rel_path).lstrip("/")
        if clean_rel.endswith(".logic.ts"):
            continue
        dst = os.path.join(target_root, clean_rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(str(content))
        updated.append(clean_rel)

    for stub_path, content in logic_stubs.items():
        clean_stub = str(stub_path).lstrip("/")
        rel_view = clean_stub[len("_logic_stubs/"):] if clean_stub.startswith("_logic_stubs/") else clean_stub
        dst_rel = f"src/views/{rel_view}"
        dst = os.path.join(target_root, dst_rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst):
            skipped_logic.append(dst_rel)
            continue
        with open(dst, "w", encoding="utf-8") as f:
            f.write(str(content))
        created_logic.append(dst_rel)

    archive_path = ""
    if save_backup_zip:
        export_dir = os.path.join(target_root, "_pde_exports")
        os.makedirs(export_dir, exist_ok=True)
        ts = datetime.now().strftime("%m%d-%H%M")
        archive_path = os.path.join(export_dir, f"pde-sync-{ts}.zip")
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for k, v in safe_files.items():
                zf.writestr(str(k).lstrip("/"), str(v))
            for k, v in logic_stubs.items():
                zf.writestr(str(k).lstrip("/"), str(v))

    return {
        "targetRoot": target_root,
        "updatedCount": len(updated),
        "createdLogicCount": len(created_logic),
        "skippedLogicCount": len(skipped_logic),
        "updated": updated,
        "createdLogic": created_logic,
        "skippedLogic": skipped_logic,
        "archivePath": archive_path,
    }
