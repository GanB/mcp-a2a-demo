"""MCP tools for document ingestion and financial data extraction."""

from __future__ import annotations

import logging
from typing import Any

from shared.schemas import (
    BalanceSheet,
    CashFlowStatement,
    FinancialData,
    IncomeStatement,
)

logger = logging.getLogger(__name__)


def _mock_financial_data(borrower_id: str) -> FinancialData:
    """Return deterministic fixture financial data for demo/testing."""
    return FinancialData(
        borrower_id=borrower_id,
        period="FY2024",
        income_statement=IncomeStatement(
            revenue=5_000_000,
            cost_of_goods_sold=2_800_000,
            gross_profit=2_200_000,
            operating_expenses=1_200_000,
            operating_income=1_000_000,
            interest_expense=150_000,
            net_income=680_000,
            depreciation_amortization=200_000,
        ),
        balance_sheet=BalanceSheet(
            total_assets=8_000_000,
            current_assets=3_200_000,
            cash_and_equivalents=800_000,
            total_liabilities=4_500_000,
            current_liabilities=1_800_000,
            long_term_debt=2_200_000,
            total_equity=3_500_000,
        ),
        cash_flow=CashFlowStatement(
            operating_cash_flow=900_000,
            investing_cash_flow=-400_000,
            financing_cash_flow=-300_000,
            net_cash_flow=200_000,
            free_cash_flow=500_000,
        ),
        extraction_confidence=0.95,
        source="mock",
    )


async def extract_financials(
    document_path: str,
    borrower_id: str = "unknown",
) -> dict[str, Any]:
    """Extract financial data from a document (PDF or JSON).

    In mock mode, returns deterministic fixture data.
    With AWS credentials, would use Textract for PDF extraction.
    """
    logger.info("Extracting financials from %s for borrower %s", document_path, borrower_id)

    # In a real implementation, this would call AWS Textract or parse JSON
    data = _mock_financial_data(borrower_id)
    return data.model_dump()


async def parse_pdf(pdf_content: str) -> dict[str, Any]:
    """Parse a base64-encoded PDF and return raw extracted text.

    Stub implementation — returns mock extraction result.
    """
    logger.info("Parsing PDF content (%d chars)", len(pdf_content))
    return {
        "pages": 3,
        "extracted_text": "Mock PDF extraction: Annual Report FY2024...",
        "tables_found": 4,
        "confidence": 0.92,
    }


# Tool definitions for MCP discovery
TOOLS = [
    {
        "name": "extract_financials",
        "description": "Extract structured financial data (income statement, balance sheet, cash flow) from a document.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "document_path": {
                    "type": "string",
                    "description": "Path or base64 content of financial document",
                },
                "borrower_id": {
                    "type": "string",
                    "description": "Unique identifier for the borrower",
                },
            },
            "required": ["document_path"],
        },
    },
    {
        "name": "parse_pdf",
        "description": "Parse a base64-encoded PDF and return raw extracted text and table data.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pdf_content": {
                    "type": "string",
                    "description": "Base64-encoded PDF content",
                },
            },
            "required": ["pdf_content"],
        },
    },
]
