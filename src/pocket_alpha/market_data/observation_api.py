"""Read-only MI-1 gateway, separate from canonical historical ingestion and execution."""

import json
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from pocket_alpha.portable.charting import annotation_projection
from pocket_alpha.portable.market_observations import dispatch

router = APIRouter(prefix="/api/v1/market-observations", tags=["Market observations"])


@router.get("")
def observations(
    response: Response,
    action: Literal["snapshot", "overview", "history", "reference", "news", "chart"] = "snapshot",
    venue: Literal["coinbase", "binance", "kucoin"] = "coinbase",
    symbol: str = "BTC-EUR",
    timeframe: Literal["1m", "5m", "15m", "1h", "1d"] = "1h",
) -> dict[str, Any]:
    response.headers["Cache-Control"] = "no-store"
    try:
        result: dict[str, Any] = json.loads(
            dispatch(
                json.dumps(dict(action=action, venue=venue, symbol=symbol, timeframe=timeframe))
            )
        )
        return result
    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(422, "Unsupported observation selection") from error


class ChartProjectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    market_id: str = Field(min_length=1, max_length=128)
    source: str = Field(min_length=1, max_length=128)
    as_of: AwareDatetime
    forecast: dict[str, Any] | None = None
    plan: dict[str, str] = Field(default_factory=dict, max_length=4)
    fills: list[dict[str, Any]] = Field(default_factory=list, max_length=200)


@router.post("/annotations")
def project_annotations(body: ChartProjectionRequest, response: Response) -> dict[str, Any]:
    response.headers["Cache-Control"] = "no-store"
    try:
        value: dict[str, Any] = json.loads(annotation_projection(body.model_dump_json()))
        return value
    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(422, "Invalid or mismatched chart record") from error
