"""Document upload endpoint."""

from __future__ import annotations

import base64
import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from mcp_server.tools.document_tools import extract_financials

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload a financial document for extraction.

    Accepts PDF or JSON files and returns extracted financial data.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    content = await file.read()
    b64_content = base64.b64encode(content).decode("utf-8")

    result = await extract_financials(
        document_path=f"upload:{file.filename}",
        borrower_id="upload",
    )

    return {
        "filename": file.filename,
        "size_bytes": len(content),
        "financial_data": result,
    }
