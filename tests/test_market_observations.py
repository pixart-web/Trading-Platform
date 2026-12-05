"""Synthetic source qualification only. No test opens a network or creates an order."""

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pocket_alpha.market_data.observation_api import router
from pocket_alpha.portable.market_observations import ECB, FED, Observations, decimal, fetch, xml

NOW = datetime.now(UTC).replace(microsecond=0)
RECEIVED = NOW.isoformat()
MS = int(NOW.timestamp()) * 1000


def encoded(value: Any) -> bytes:
    return json.dumps(value).encode()


def fixture(venue: str, *, crossed: bool = False) -> Any:
    def get(url: str) -> tuple[bytes, str]:
        if "book" in url or "depth" in url:
            value = dict(
                bids=[["100", "2"]],
                asks=[["99" if crossed else "101", "3"]],
                sequence="123",
                time=MS,
            )
        elif url.endswith("/ticker"):
            value = dict(price="110", time=RECEIVED)
        elif venue == "coinbase":
            value = dict(last="110", open="100", high="120", low="90", volume="50")
        elif venue == "binance":
            value = dict(
                symbol="BTCUSDT",
                lastPrice="110",
                openPrice="100",
                highPrice="120",
                lowPrice="90",
                volume="50",
                closeTime=MS,
            )
        else:
            value = dict(
                symbol="BTC-USDT",
                last="110",
                high="120",
                low="90",
                vol="50",
                changeRate="0.1",
                changePrice="10",
                time=MS,
            )
        return encoded(dict(code="200000", data=value) if venue == "kucoin" else value), RECEIVED

    return get


@pytest.mark.parametrize(
    "venue,symbol", [("coinbase", "BTC-EUR"), ("binance", "BTC-USDT"), ("kucoin", "BTC-USDT")]
)
def test_exact_normalization_and_depth(venue: str, symbol: str) -> None:
    value = Observations(fixture(venue)).run("snapshot", venue, symbol, "1h")
    assert value["errors"] == {}
    assert value["stats"]["change_pct"] == "10.0000"
    assert value["stats"]["open"] == "100"
    assert value["book"]["bids_notional"] == "200"
    assert value["book"]["asks_notional"] == "303"
    assert value["book"]["spread_bps"] == "99.5025"
    assert value["book"]["received_at"] == RECEIVED
    assert value["ticker"]["event_at"] == (RECEIVED if venue == "coinbase" else None)


@pytest.mark.parametrize(
    "venue,symbol", [("coinbase", "BTC-EUR"), ("binance", "BTC-USDT"), ("kucoin", "BTC-USDT")]
)
def test_crossed_book_failure_preserves_other_panels(venue: str, symbol: str) -> None:
    value = Observations(fixture(venue, crossed=True)).run("snapshot", venue, symbol, "1h")
    assert value["book"] is None and "book" in value["errors"]
    assert value["stats"]["last"] == "110"


@pytest.mark.parametrize("venue", ["coinbase", "binance", "kucoin"])
def test_history_retains_gaps_and_receipt_without_filling(venue: str) -> None:
    opened = int(NOW.timestamp()) // 3600 * 3600 - 3600
    rows = {
        "coinbase": [[opened, "90", "120", "100", "110", "50"]],
        "binance": [
            [
                opened * 1000,
                "100",
                "120",
                "90",
                "110",
                "50",
                (opened + 3600) * 1000 - 1,
                "0",
                1,
                "0",
                "0",
                "0",
            ]
        ],
        "kucoin": [[str(opened), "100", "110", "120", "90", "50", "0"]],
    }

    def get(url: str) -> tuple[bytes, str]:
        value = rows[venue]
        return encoded(dict(code="200000", data=value) if venue == "kucoin" else value), RECEIVED

    value = Observations(get).run(
        "history", venue, "BTC-EUR" if venue == "coinbase" else "BTC-USDT", "1h"
    )
    assert value["errors"] == {}
    history = value["history"]
    assert len(history["candles"]) == 1 and history["missing_intervals"] == 239
    assert history["candles"][0]["close"] == "110"
    assert history["candles"][0]["received_at"] == RECEIVED


def test_exact_kucoin_change_uses_change_price_not_rounded_rate() -> None:
    def get(url: str) -> tuple[bytes, str]:
        value = dict(
            symbol="BTC-USDT",
            last="110",
            high="120",
            low="90",
            vol="50",
            changeRate="0.0909",
            changePrice="10",
            time=MS,
        )
        return encoded(dict(code="200000", data=value)), RECEIVED

    assert (
        Observations(get).run("snapshot", "kucoin", "BTC-USDT", "1h")["stats"]["change_pct"]
        == "10.0000"
    )


def test_malformed_provider_does_not_create_fallback() -> None:
    def broken(url: str) -> tuple[bytes, str]:
        return b"{}", RECEIVED

    result = Observations(broken).run("snapshot", "coinbase", "BTC-EUR", "1h")
    assert set(result["errors"]) == {"stats", "ticker", "book"}
    assert result["stats"] is result["book"] is result["ticker"] is None


@pytest.mark.parametrize(
    "value", ["NaN", "Infinity", "-1", "0", "1e9999", True, "1.0000000000000000001"]
)
def test_invalid_money_is_rejected(value: Any) -> None:
    with pytest.raises(ValueError):
        decimal(value)


def test_reference_and_news_keep_publication_and_units() -> None:
    day = NOW.date().isoformat()

    def get(url: str) -> tuple[bytes, str]:
        if url == ECB:
            body = (
                f'<Envelope><Cube><Cube time="{day}">'
                '<Cube currency="USD" rate="1.12345"/>'
                '<Cube currency="JPY" rate="167.10"/></Cube></Cube></Envelope>'
            )
        else:
            assert url == FED
            body = (
                "<rss><channel><item><title>SYNTHETIC QUALIFICATION RELEASE</title>"
                "<link>https://www.federalreserve.gov/newsevents/test.htm</link>"
                "<pubDate>Mon, 01 Jan 2024 12:00:00 GMT</pubDate></item></channel></rss>"
            )
        return body.encode(), RECEIVED

    reference = Observations(get).run("reference", "coinbase", "BTC-EUR", "1h")["reference"]
    assert reference["rates"][0] == dict(currency="USD", per_eur="1.12345")
    assert (
        reference["fixing_date"] == day and reference["cadence"] == "DAILY_REFERENCE_NOT_TRADABLE"
    )
    news = Observations(get).run("news", "coinbase", "BTC-EUR", "1h")["news"]
    assert news["items"][0]["published_at"] == "2024-01-01T12:00:00+00:00"
    assert news["received_at"] == RECEIVED


def test_xml_entity_and_external_origins_are_rejected() -> None:
    with pytest.raises(ValueError, match="forbidden"):
        xml(b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>')
    for url in (
        "http://api.exchange.coinbase.com/products/BTC-EUR/stats",
        "https://example.com",
        "https://api.kucoin.com/api/v1/accounts",
    ):
        with pytest.raises(ValueError, match="Unapproved"):
            fetch(url)


def test_wrong_provider_identity_and_future_time_fail_closed() -> None:
    def wrong(url: str) -> tuple[bytes, str]:
        value = json.loads(fixture("binance")(url)[0])
        value["symbol"] = "ETHUSDT"
        return encoded(value), RECEIVED

    result = Observations(wrong).run("snapshot", "binance", "BTC-USDT", "1h")
    assert result["stats"] is None

    def future(url: str) -> tuple[bytes, str]:
        return encoded(dict(price="110", time="2999-01-01T00:00:00Z")), RECEIVED

    assert Observations(future).run("snapshot", "coinbase", "BTC-EUR", "1h")["ticker"] is None


def test_api_does_not_accept_arbitrary_venues_or_symbols() -> None:
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    for query in ("venue=unknown", "symbol=BTC-USD", "action=execute", "timeframe=1w"):
        assert client.get("/api/v1/market-observations?" + query).status_code == 422
    assert urlsplit(ECB).hostname == "www.ecb.europa.eu"
    assert Decimal("100") + Decimal("0.00000001") == Decimal("100.00000001")


def test_large_valid_book_is_bounded_after_validation() -> None:
    def get(url: str) -> tuple[bytes, str]:
        value = dict(
            bids=[[str(10000 - i), "1"] for i in range(1200)],
            asks=[[str(10001 + i), "1"] for i in range(1200)],
        )
        return encoded(value), RECEIVED

    book = Observations(get).run("snapshot", "coinbase", "BTC-EUR", "1h")["book"]
    assert len(book["bids"]) == len(book["asks"]) == 20
    assert book["bids_notional"] == str(sum(10000 - i for i in range(20)))


def test_source_volume_retains_precision_without_rounding_prices() -> None:
    def get(url: str) -> tuple[bytes, str]:
        row = dict(
            symbol="BTC-USDT",
            last="110",
            high="120",
            low="90",
            vol="23975.55691288163490078462",
            changeRate="0.1",
            changePrice="10",
            time=MS,
        )
        return encoded(dict(code="200000", data=row)), RECEIVED

    row = Observations(get).run("snapshot", "kucoin", "BTC-USDT", "1h")["stats"]
    assert row["volume_base"] == "23975.55691288163490078462"
    with pytest.raises(ValueError):
        decimal("1.1234567890123456789")


def test_provider_retry_after_is_respected_without_early_polling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from email.message import Message
    from io import BytesIO
    from urllib.error import HTTPError

    from pocket_alpha.portable import market_observations as module

    calls: list[str] = []

    class Opener:
        def open(self, request: Any, **kwargs: Any) -> Any:
            calls.append(request.full_url)
            headers = Message()
            headers["Retry-After"] = "120"
            raise HTTPError(request.full_url, 429, "rate limited", headers, BytesIO(b""))

    monkeypatch.setattr(module, "_CACHE", {})
    monkeypatch.setattr(module, "_BLOCKED", {})
    monkeypatch.setattr(module, "_LAST", 0)
    monkeypatch.setattr(module, "build_opener", lambda *args: Opener())
    with pytest.raises(ValueError, match="rejected"):
        module.fetch("https://api.exchange.coinbase.com/products/BTC-EUR/stats")
    with pytest.raises(ValueError, match="embargo"):
        module.fetch("https://api.exchange.coinbase.com/products/ETH-EUR/stats")
    assert len(calls) == 1
