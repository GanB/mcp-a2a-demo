"""Central configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel


class Settings(BaseModel):
    aws_region: str = "us-east-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    mcp_server_url: str = "http://mcp:8001"
    redis_url: str = "redis://redis:6379"
    api_secret_key: str = "change_this_in_production"
    mock_aws: bool = True

    # Risk scoring weights (must sum to 1.0)
    weight_credit_history: float = 0.30
    weight_financial_strength: float = 0.35
    weight_collateral: float = 0.20
    weight_market: float = 0.15

    # Credit policy thresholds
    min_risk_score: float = 40.0
    max_ltv: float = 0.80
    min_dscr: float = 1.25


@lru_cache
def get_settings() -> Settings:
    return Settings(
        aws_region=os.getenv("AWS_REGION", "us-east-1"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", ""),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", ""),
        bedrock_model_id=os.getenv(
            "BEDROCK_MODEL_ID",
            "anthropic.claude-3-5-sonnet-20241022-v2:0",
        ),
        mcp_server_url=os.getenv("MCP_SERVER_URL", "http://mcp:8001"),
        redis_url=os.getenv("REDIS_URL", "redis://redis:6379"),
        api_secret_key=os.getenv("API_SECRET_KEY", "change_this_in_production"),
        mock_aws=os.getenv("MOCK_AWS", "true").lower() in ("true", "1", "yes"),
        weight_credit_history=float(os.getenv("WEIGHT_CREDIT_HISTORY", "0.30")),
        weight_financial_strength=float(
            os.getenv("WEIGHT_FINANCIAL_STRENGTH", "0.35")
        ),
        weight_collateral=float(os.getenv("WEIGHT_COLLATERAL", "0.20")),
        weight_market=float(os.getenv("WEIGHT_MARKET", "0.15")),
        min_risk_score=float(os.getenv("MIN_RISK_SCORE", "40.0")),
        max_ltv=float(os.getenv("MAX_LTV", "0.80")),
        min_dscr=float(os.getenv("MIN_DSCR", "1.25")),
    )
