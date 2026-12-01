"""Bounded credential-free Coinbase observations for the local desktop host."""

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from pocket_alpha.common.public_http import PublicClient


class PublicMarkets:
    def __init__(self) -> None:
        self.client = PublicClient()

    def products(self) -> dict[str, dict[str, str]]:
        body, _ = self.client.get("https://api.exchange.coinbase.com/products")
        rows = json.loads(body)
        return {
            p["id"]: {"step": p["base_increment"], "minimum": p["min_market_funds"]}
            for p in rows
            if p.get("id", "").endswith("-EUR")
            and p.get("status") == "online"
            and not p.get("trading_disabled", False)
            and p.get("min_market_funds")
        }

    def candles(self, market: str) -> list[dict[str, object]]:
        import re

        if not re.fullmatch(r"[A-Z0-9]{2,16}-EUR", market):
            raise ValueError("Invalid market")
        now = datetime.now(UTC)
        end = now.replace(minute=0, second=0, microsecond=0)
        start = end - timedelta(hours=240)
        query = urlencode(dict(start=start.isoformat(), end=end.isoformat(), granularity=3600))
        body, received = self.client.get(
            f"https://api.exchange.coinbase.com/products/{market}/candles?{query}"
        )
        rows = json.loads(body, parse_float=Decimal)
        if not isinstance(rows, list) or len(rows) > 1024:
            raise ValueError("Provider normalization budget exceeded")
        result = []
        for row in rows:
            if not isinstance(row, list) or len(row) != 6:
                raise ValueError("Malformed public observation")
            opened = datetime.fromtimestamp(row[0], UTC)
            if not start <= opened < end:
                continue
            low, high, opening, close, volume = map(lambda v: Decimal(str(v)), row[1:])
            if (
                not all(v.is_finite() for v in (low, high, opening, close, volume))
                or min(low, opening, close) <= 0
                or high < max(opening, close)
                or low > min(opening, close)
                or volume < 0
            ):
                raise ValueError("Invalid OHLCV")
            result.append(
                dict(
                    market_id=market,
                    timeframe="1h",
                    open_time=opened.isoformat(),
                    close_time=(opened + timedelta(hours=1)).isoformat(),
                    open=str(opening),
                    high=str(high),
                    low=str(low),
                    close=str(close),
                    volume=str(volume),
                    source="coinbase-exchange-public",
                    received_at=received.isoformat(),
                    synthetic=False,
                )
            )
        result.sort(key=lambda b: str(b["open_time"]))
        if not result:
            raise ValueError("No actual provider observations")
        return result
