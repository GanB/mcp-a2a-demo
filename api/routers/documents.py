"""Document upload endpoint."""

from __future__ import annotations

import logging
import os
import re

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from slowapi import Limiter

from api.rate_limit import limiter
from api.security import audit_log, require_api_key
from mcp_server.tools.document_tools import extract_financials
from shared.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

# Strict filename pattern: alphanumeric, hyphens, underscores, dots only
_SAFE_FILENAME_RE = re.compile(r"^[\w\-. ]+$")


def _sanitize_filename(filename: str) -> str:
    """Strip path components and reject unsafe characters."""
    name = os.path.basename(filename)
    if not name or not _SAFE_FILENAME_RE.match(name):
        raise HTTPException(status_code=400, detail="Invalid filename")
    return name


@router.post("/upload")
@limiter.limit("10/minute")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    api_key: str = Depends(require_api_key),
):
    """Upload a financial document for extraction.

    Accepts PDF or JSON files (max 10 MB) and returns extracted financial data.
    """
    settings = get_settings()

    # Validate filename
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    safe_name = _sanitize_filename(file.filename)

    # Validate content type
    if file.content_type and file.content_type not in settings.allowed_upload_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. "
                   f"Allowed: {', '.join(settings.allowed_upload_types)}",
        )

    # Validate file extension
    ext = os.path.splitext(safe_name)[1].lower()
    if ext not in (".pdf", ".json"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension: {ext}. Allowed: .pdf, .json",
        )

    # Read with size limit
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.max_upload_bytes // (1024 * 1024)} MB",
        )

    result = await extract_financials(
        document_path=f"upload:{safe_name}",
        borrower_id="upload",
    )

    audit_log("document_upload", request=request, api_key=api_key,
              detail=f"filename={safe_name} size={len(content)}")

    return {
        "filename": safe_name,
        "size_bytes": len(content),
        "financial_data": result,
    }
