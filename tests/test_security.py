"""Security-focused tests for upload validation, tool arg validation, error sanitization."""

import pytest
from httpx import AsyncClient, ASGITransport
from api.main import app
from mcp_server.server import _validate_tool_args


# ── Tool argument validation ───────────────────────────────────────────────

def test_validate_tool_args_valid():
    result = _validate_tool_args("extract_financials", {
        "document_path": "test.pdf",
        "borrower_id": "b-001",
    })
    assert result == {"document_path": "test.pdf", "borrower_id": "b-001"}


def test_validate_tool_args_rejects_unknown():
    with pytest.raises(ValueError, match="Unknown arguments"):
        _validate_tool_args("extract_financials", {
            "document_path": "test.pdf",
            "__import__": "os",
        })


def test_validate_tool_args_empty():
    result = _validate_tool_args("get_policy_rules", {})
    assert result == {}


# ── Upload validation ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_upload_rejects_oversized_file():
    transport = ASGITransport(app=app)
    # Create content larger than 10 MB
    huge_content = b"x" * (11 * 1024 * 1024)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("big.pdf", huge_content, "application/pdf")},
        )
    assert resp.status_code == 413


@pytest.mark.asyncio
async def test_upload_rejects_bad_extension():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("malware.exe", b"MZ...", "application/pdf")},
        )
    assert resp.status_code == 400
    assert "extension" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_upload_rejects_bad_content_type():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.pdf", b"content", "text/html")},
        )
    assert resp.status_code == 400
    assert "unsupported file type" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_upload_rejects_path_traversal_filename():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("../../etc/passwd", b"content", "application/pdf")},
        )
    # os.path.basename strips path, then regex rejects "etc/passwd"-like names
    # The sanitization should catch this
    assert resp.status_code == 400


# ── Error sanitization ─────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_mcp_tool_error_does_not_leak_details():
    """MCP server should return generic error, not stack trace."""
    from mcp_server.server import app as mcp_app

    transport = ASGITransport(app=mcp_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Unknown argument should be rejected by validation
        resp = await client.post("/tools/call", json={
            "name": "extract_financials",
            "arguments": {"document_path": "test.pdf", "__injected__": "malicious"},
        })
    assert resp.status_code == 400
    detail = resp.json().get("detail", "")
    assert "Unknown arguments" in detail
    assert "Traceback" not in detail
    assert "File " not in detail


@pytest.mark.asyncio
async def test_mcp_tool_internal_error_is_generic():
    """MCP server 500 errors should not expose internal details."""
    from mcp_server.server import app as mcp_app

    transport = ASGITransport(app=mcp_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Call a tool with wrong type that passes validation but fails execution
        resp = await client.post("/tools/call", json={
            "name": "calculate_ratios",
            "arguments": {"borrower_id": None},  # None will cause internal error
        })
    # Either it handles gracefully or returns generic error
    if resp.status_code == 500:
        detail = resp.json().get("detail", "")
        assert detail == "Internal tool execution error"
        assert "Traceback" not in detail


@pytest.mark.asyncio
async def test_credit_status_error_is_sanitized():
    """Error field in status response should not leak internal details."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Submit an evaluation
        resp = await client.post("/api/v1/credit/evaluate", json={
            "borrower_name": "Test",
            "loan_amount": 100000,
        })
        task_id = resp.json()["task_id"]

        # Check status — error field should be None or generic
        resp = await client.get(f"/api/v1/credit/{task_id}")
        data = resp.json()
        if data.get("error"):
            assert "Traceback" not in data["error"]
            assert "Exception" not in data["error"]
