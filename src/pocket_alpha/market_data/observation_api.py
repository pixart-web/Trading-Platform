"""Read-only MI-1 gateway, separate from canonical historical ingestion and execution."""

import json
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response

from pocket_alpha.portable.market_observations import dispatch

router = APIRouter(prefix="/api/v1/market-observations", tags=["Market observations"])


@router.get("")
def observations(
    response: Response,
    action: Literal["snapshot", "overview", "history", "reference", "news"] = "snapshot",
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
