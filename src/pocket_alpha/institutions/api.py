"""Internal single-workspace research API; public market-data scope, no broker access."""

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from pocket_alpha.portable.institutional_feed import dispatch

router = APIRouter(prefix="/api/v1/institutions", tags=["Institutional research"])


class ResearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(default="state", max_length=16)
    cik: str | None = Field(default=None, max_length=10)
    name: str = Field(default="", max_length=160)
    user_agent: str = Field(default="", max_length=200)
    accession: str = Field(default="", max_length=20)
    filed_date: str = Field(default="", max_length=10)
    cover_xml: str = Field(default="", max_length=200000)
    holdings_xml: str = Field(default="", max_length=4000000)
    offset: int = Field(default=0, ge=0, le=10000)


@router.post("/workspace")
def workspace(body: ResearchRequest, request: Request) -> dict[str, Any]:
    try:
        result = json.loads(
            dispatch(
                str(request.app.state.settings.institutional_store_path), body.model_dump_json()
            )
        )
        if not isinstance(result, dict):
            raise ValueError("Invalid research response")
        return result
    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(status_code=422, detail=str(error)[:250]) from error
