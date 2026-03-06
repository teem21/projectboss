"""WP-11 / WP-14: Document upload and analysis endpoints"""
from __future__ import annotations

import os
import tempfile
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, UploadFile
from core.auth import get_current_user, require_project_access
from core.database import get_db
from services.document_analysis import DocumentAnalysisService

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])
_analysis_service = DocumentAnalysisService()

ALLOWED_TYPES = {"pdf", "docx", "txt", "csv", "png", "jpg", "jpeg", "md"}
MAX_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB


async def _analyze_and_save(doc_id: str, file_path: str, file_type: str) -> None:
    try:
        content = await _analysis_service.extract_text(file_path, file_type)
        analysis = await _analysis_service.analyze(content, file_type)
        get_db().table("documents").update({"analysis_result": analysis}).eq("id", doc_id).execute()
    except Exception:
        pass
    finally:
        try:
            os.unlink(file_path)
        except OSError:
            pass


@router.get("/")
async def list_documents(project_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    result = get_db().table("documents").select("*").eq("project_id", project_id).order("created_at", desc=True).execute()
    return result.data or []


@router.post("/upload", status_code=201)
async def upload_document(project_id: str, request: Request, file: UploadFile, background_tasks: BackgroundTasks):
    user = await get_current_user(request)
    await require_project_access(project_id, user)

    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_TYPES:
        raise HTTPException(400, f"File type '{ext}' not allowed")

    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(400, "File exceeds 50 MB limit")

    # Save temp file for analysis
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    doc_id = str(uuid.uuid4())
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    db.table("documents").insert({
        "id": doc_id,
        "project_id": project_id,
        "name": file.filename,
        "file_url": tmp_path,  # In production: upload to Supabase Storage
        "file_type": ext,
        "uploaded_by": user.id,
        "created_at": now,
    }).execute()

    background_tasks.add_task(_analyze_and_save, doc_id, tmp_path, ext)
    return {"id": doc_id, "name": file.filename, "status": "processing"}


@router.get("/{doc_id}")
async def get_document(project_id: str, doc_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    result = get_db().table("documents").select("*").eq("id", doc_id).single().execute()
    if not result.data:
        raise HTTPException(404, "Document not found")
    return result.data


@router.delete("/{doc_id}", status_code=204)
async def delete_document(project_id: str, doc_id: str, request: Request):
    user = await get_current_user(request)
    await require_project_access(project_id, user)
    get_db().table("documents").delete().eq("id", doc_id).eq("project_id", project_id).execute()
