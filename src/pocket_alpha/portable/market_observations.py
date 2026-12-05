"""MI-1: bounded public observations shared by all hosts; no order/forecast authority."""

import json
import math
import re
import threading
import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Context, Decimal, localcontext
from email.utils import parsedate_to_datetime
from functools import partial
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree.ElementTree import Element, SubElement
from xml.parsers import expat

VERSION = "market-observations-1"
BASES = ("BTC", "ETH", "SOL", "XRP", "ADA", "AVAX")
VENUES = {"coinbase": "EUR", "binance": "USDT", "kucoin": "USDT"}
FRAMES = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "1d": 86400}
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
FED = "https://www.federalreserve.gov/feeds/press_all.xml"
_CACHE: dict[str, tuple[float, bytes, str]] = {}
_LOCK = threading.Lock()
_LAST = 0.0
_BLOCKED: dict[str, float] = {}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def fetch(url: str) -> tuple[bytes, str]:
    """Fixed origins/resources only; cache receipts, never rejuvenate old data."""
    global _LAST
    allowed = (
        r"https://api\.exchange\.coinbase\.com/products/[A-Z]+-EUR/(?:ticker|stats|book\?level=2|candles\?.+)",
        r"https://data-api\.binance\.vision/api/v3/(?:ticker/24hr|depth|klines)\?.+",
        r"https://api\.kucoin\.com/api/v1/market/(?:stats|candles|orderbook/level2_20)\?.+",
    )
    if url not in (ECB, FED) and not any(re.fullmatch(pattern, url) for pattern in allowed):
        raise ValueError("Unapproved observation resource")
    with _LOCK:
        cached = _CACHE.get(url)
        ttl = 300 if url in (ECB, FED) else 30 if "candles" in url or "klines" in url else 5
        if cached and time.monotonic() - cached[0] < ttl:
            return cached[1], cached[2]
        time.sleep(max(0, 0.25 - (time.monotonic() - _LAST)))
        _LAST = time.monotonic()
        origin = urlsplit(url).netloc
        if time.monotonic() < _BLOCKED.get(origin, 0):
            raise ValueError("Provider retry embargo active")
        try:
            with build_opener(NoRedirect).open(
                Request(
                    url,
                    headers={
                        "User-Agent": "PocketAlpha/0.4 public-research",
                        "Accept": "application/json,application/xml",
                    },
                ),
                timeout=6,
            ) as response:
                body = bytes(response.read(1_000_001))
        except HTTPError as error:
            with error:
                if error.code in {418, 429, 503}:
                    header = error.headers.get("Retry-After", "30")
                    try:
                        delay = float(header)
                    except ValueError:
                        try:
                            delay = (
                                parsedate_to_datetime(header) - datetime.now(UTC)
                            ).total_seconds()
                        except (TypeError, ValueError):
                            delay = 30
                    if not math.isfinite(delay):
                        delay = float("inf")
                    _BLOCKED[origin] = time.monotonic() + max(30, delay)
            raise ValueError("Public source request rejected") from None
        if len(body) > 1_000_000:
            raise ValueError("Observation byte budget exceeded")
        received = datetime.now(UTC).isoformat()
        if len(_CACHE) >= 64:
            del _CACHE[min(_CACHE, key=lambda key: _CACHE[key][0])]
        _CACHE[url] = (time.monotonic(), body, received)
        return body, received


def decimal(value: Any, *, zero: bool = False, fractional: int = 18) -> Decimal:
    text = str(value)
    if (
        not re.fullmatch(rf"[0-9]{{1,20}}(?:\.[0-9]{{1,{fractional}}})?", text)
        or len(text.replace(".", "")) > 38
    ):
        raise ValueError("Invalid market numeric value")
    number = Decimal(text)
    if number < 0 or (number == 0 and not zero):
        raise ValueError("Nonpositive market value")
    return number


def stamp(value: Any, received: str, *, milliseconds: bool = False) -> str:
    at = (
        datetime.fromtimestamp(int(value) / 1000, UTC)
        if milliseconds
        else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    )
    receipt = datetime.fromisoformat(received)
    if at.tzinfo is None or receipt.tzinfo is None or at > receipt + timedelta(seconds=5):
        raise ValueError("Invalid/future source timestamp")
    return at.astimezone(UTC).isoformat()


def xml(body: bytes) -> Element:
    if len(body) > 1_000_000:
        raise ValueError("XML byte budget exceeded")
    parser = expat.ParserCreate(namespace_separator="}")
    stack: list[Element] = []
    root: Element | None = None
    nodes = 0

    def reject(*args: Any) -> None:
        raise ValueError("XML entities/DTD are forbidden")

    def start(name: str, attrs: dict[str, str]) -> None:
        nonlocal root, nodes
        nodes += 1
        if nodes > 4096 or len(stack) >= 20:
            raise ValueError("XML structural budget exceeded")
        tag = name.split("}")[-1]
        element = SubElement(stack[-1], tag, attrs) if stack else Element(tag, attrs)
        if root is None:
            root = element
        stack.append(element)

    def chars(text: str) -> None:
        if stack:
            value = (stack[-1].text or "") + text
            if len(value) > 32000:
                raise ValueError("XML text budget exceeded")
            stack[-1].text = value

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda name: stack.pop()
    parser.CharacterDataHandler = chars
    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = lambda *args: 0
    parser.Parse(body, True)
    if root is None:
        raise ValueError("Empty XML")
    return root


class Observations:
    def __init__(self, get: Callable[[str], tuple[bytes, str]] = fetch):
        self.get = get

    def document(self, url: str) -> tuple[Any, str]:
        raw, received = self.get(url)
        if len(raw) > 1_000_000:
            raise ValueError("Observation byte budget exceeded")
        value = json.loads(raw, parse_float=Decimal)
        if urlsplit(url).hostname == "api.kucoin.com":
            if value.get("code") != "200000":
                raise ValueError("KuCoin source unavailable")
            value = value["data"]
        return value, received

    def stats(self, venue: str, symbol: str) -> dict[str, Any]:
        if venue == "coinbase":
            row, received = self.document(
                f"https://api.exchange.coinbase.com/products/{symbol}/stats"
            )
            last, opening, high, low, volume = (
                decimal(row[key], zero=key == "volume", fractional=30 if key == "volume" else 18)
                for key in ("last", "open", "high", "low", "volume")
            )
            at = None
        elif venue == "binance":
            row, received = self.document(
                "https://data-api.binance.vision/api/v3/ticker/24hr?"
                + urlencode({"symbol": symbol.replace("-", "")})
            )
            if row["symbol"] != symbol.replace("-", ""):
                raise ValueError("Provider symbol mismatch")
            last, opening, high, low, volume = (
                decimal(row[key], zero=key == "volume", fractional=30 if key == "volume" else 18)
                for key in ("lastPrice", "openPrice", "highPrice", "lowPrice", "volume")
            )
            at = stamp(row["closeTime"], received, milliseconds=True)
        else:
            row, received = self.document(
                "https://api.kucoin.com/api/v1/market/stats?" + urlencode({"symbol": symbol})
            )
            if row["symbol"] != symbol:
                raise ValueError("Provider symbol mismatch")
            last, high, low, volume = (
                decimal(row[key], zero=key == "vol", fractional=30 if key == "vol" else 18)
                for key in ("last", "high", "low", "vol")
            )
            change = Decimal(str(row["changeRate"]))
            if not change.is_finite() or change <= -1 or len(str(change)) > 40:
                raise ValueError("Invalid source change rate")
            delta = str(row["changePrice"])
            opening = last - (Decimal(-1) if delta.startswith("-") else Decimal(1)) * decimal(
                delta.lstrip("-"), zero=True
            )
            if opening <= 0:
                raise ValueError("Invalid source opening price")
            at = stamp(row["time"], received, milliseconds=True)
        if not low <= last <= high or low > high:
            raise ValueError("Invalid 24h range")
        return dict(
            symbol=symbol,
            venue=venue,
            quote_currency=VENUES[venue],
            last=str(last),
            open=str(opening),
            high=str(high),
            low=str(low),
            volume_base=str(volume),
            change_pct=str(((last / opening - 1) * 100).quantize(Decimal("0.0001"))),
            event_at=at,
            received_at=received,
            source=f"{venue}-public",
            window="rolling24h",
        )

    def book(self, venue: str, symbol: str) -> dict[str, Any]:
        if venue == "coinbase":
            url = f"https://api.exchange.coinbase.com/products/{symbol}/book?level=2"
        elif venue == "binance":
            url = "https://data-api.binance.vision/api/v3/depth?" + urlencode(
                {"symbol": symbol.replace("-", ""), "limit": 20}
            )
        else:
            url = "https://api.kucoin.com/api/v1/market/orderbook/level2_20?" + urlencode(
                {"symbol": symbol}
            )
        row, received = self.document(url)
        result: dict[str, Any] = dict(
            received_at=received,
            source=f"{venue}-public",
            sequence=str(row.get("sequence", row.get("lastUpdateId", ""))),
            event_at=stamp(row["time"], received, milliseconds=True) if venue == "kucoin" else None,
        )
        for side, reverse in (("bids", True), ("asks", False)):
            levels = row[side]
            if not isinstance(levels, list) or not 1 <= len(levels) <= 10000:
                raise ValueError("Invalid depth count")
            parsed = [
                (decimal(item[0]), decimal(item[1]))
                for item in levels
                if isinstance(item, list) and 2 <= len(item) <= 3
            ]
            prices = [p for p, q in parsed]
            if len(parsed) != len(levels) or prices != sorted(set(prices), reverse=reverse):
                raise ValueError("Unordered or duplicate book")
            result[side] = [
                dict(price=str(p), quantity=str(q), notional=str(p * q)) for p, q in parsed[:20]
            ]
            result[side + "_notional"] = str(sum((p * q for p, q in parsed[:20]), Decimal(0)))
        bid, ask = Decimal(result["bids"][0]["price"]), Decimal(result["asks"][0]["price"])
        if bid >= ask:
            raise ValueError("Crossed order book")
        result.update(
            bid=str(bid),
            ask=str(ask),
            spread=str(ask - bid),
            spread_bps=str(((ask - bid) / ((ask + bid) / 2) * 10000).quantize(Decimal("0.0001"))),
        )
        return result

    def ticker(self, venue: str, symbol: str) -> dict[str, Any]:
        if venue != "coinbase":
            value = self.stats(venue, symbol)
            value["event_at"] = None  # Stats snapshot/window time is not last-trade time.
            return value
        row, received = self.document(f"https://api.exchange.coinbase.com/products/{symbol}/ticker")
        return dict(
            last=str(decimal(row["price"])),
            event_at=stamp(row["time"], received),
            received_at=received,
            source="coinbase-public",
        )

    def history(self, venue: str, symbol: str, frame: str) -> dict[str, Any]:
        seconds = FRAMES[frame]
        now = datetime.now(UTC)
        end = int(now.timestamp()) // seconds * seconds
        start = end - 240 * seconds
        if venue == "coinbase":
            url = f"https://api.exchange.coinbase.com/products/{symbol}/candles?" + urlencode(
                dict(
                    start=datetime.fromtimestamp(start, UTC).isoformat(),
                    end=datetime.fromtimestamp(end, UTC).isoformat(),
                    granularity=seconds,
                )
            )
        elif venue == "binance":
            url = "https://data-api.binance.vision/api/v3/klines?" + urlencode(
                dict(
                    symbol=symbol.replace("-", ""),
                    interval=frame,
                    startTime=start * 1000,
                    endTime=end * 1000 - 1,
                    limit=240,
                )
            )
        else:
            types = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "1hour", "1d": "1day"}
            url = "https://api.kucoin.com/api/v1/market/candles?" + urlencode(
                dict(symbol=symbol, type=types[frame], startAt=start, endAt=end)
            )
        rows, received = self.document(url)
        if not isinstance(rows, list) or len(rows) > 301:
            raise ValueError("Historical row budget exceeded")
        bars = []
        for row in rows:
            expected = {"coinbase": 6, "binance": 12, "kucoin": 7}[venue]
            if not isinstance(row, list) or len(row) != expected:
                raise ValueError("Malformed candle")
            if not re.fullmatch(r"[0-9]{1,16}", str(row[0])):
                raise ValueError("Invalid candle epoch")
            opened = int(row[0]) // (1000 if venue == "binance" else 1)
            if not start <= opened < end:
                continue
            if venue == "binance" and int(row[6]) != (opened + seconds) * 1000 - 1:
                raise ValueError("Invalid inclusive candle close")
            if opened % seconds:
                raise ValueError("Misaligned candle")
            values = [
                row[i]
                for i in (
                    (3, 2, 1, 4, 5)
                    if venue == "coinbase"
                    else (1, 2, 3, 4, 5)
                    if venue == "binance"
                    else (1, 3, 4, 2, 5)
                )
            ]
            opening, high, low, close, volume = [
                decimal(v, zero=i == 4, fractional=30 if i == 4 else 18)
                for i, v in enumerate(values)
            ]
            if not low <= min(opening, close) <= max(opening, close) <= high:
                raise ValueError("Invalid OHLC")
            closed = datetime.fromtimestamp(opened + seconds, UTC).isoformat()
            stamp(closed, received)
            bars.append(
                dict(
                    market_id=symbol,
                    timeframe=frame,
                    open_time=datetime.fromtimestamp(opened, UTC).isoformat(),
                    close_time=closed,
                    open=str(opening),
                    high=str(high),
                    low=str(low),
                    close=str(close),
                    volume=str(volume),
                    source=f"{venue}-public",
                    received_at=received,
                )
            )
        bars.sort(key=lambda b: b["open_time"])
        if len({b["open_time"] for b in bars}) != len(bars):
            raise ValueError("Duplicate candles")
        return dict(
            candles=bars,
            missing_intervals=240 - len(bars),
            received_at=received,
            source=f"{venue}-public",
        )

    def reference(self) -> dict[str, Any]:
        body, received = self.get(ECB)
        root = xml(body)
        dates = [node for node in root.iter("Cube") if "time" in node.attrib]
        if len(dates) != 1:
            raise ValueError("Ambiguous ECB fixing")
        day = date.fromisoformat(dates[0].attrib["time"])
        if day > datetime.fromisoformat(received).date():
            raise ValueError("Future reference date")
        rows = []
        for node in dates[0]:
            currency = node.attrib["currency"]
            if not re.fullmatch(r"[A-Z]{3}", currency) or currency == "EUR":
                raise ValueError("Invalid reference currency")
            rows.append(dict(currency=currency, per_eur=str(decimal(node.attrib["rate"]))))
        if not 1 <= len(rows) <= 64 or len({r["currency"] for r in rows}) != len(rows):
            raise ValueError("Invalid reference coverage")
        return dict(
            rates=rows,
            fixing_date=day.isoformat(),
            received_at=received,
            source="ECB",
            source_url=ECB,
            cadence="DAILY_REFERENCE_NOT_TRADABLE",
        )

    def news(self) -> dict[str, Any]:
        body, received = self.get(FED)
        rows = []
        for node in xml(body).iter("item"):
            title, link, published = (
                node.findtext(key) or "" for key in ("title", "link", "pubDate")
            )
            parts = urlsplit(link)
            if (
                not title
                or len(title) > 2048
                or parts.scheme != "https"
                or parts.hostname != "www.federalreserve.gov"
                or parts.username
                or parts.password
            ):
                raise ValueError("Invalid official news item")
            at = parsedate_to_datetime(published)
            rows.append(dict(title=title, url=link, published_at=stamp(at.isoformat(), received)))
        rows.sort(key=lambda row: row["published_at"], reverse=True)
        return dict(
            items=rows[:20],
            received_at=received,
            source="Federal Reserve",
            source_url=FED,
            scope="Official Fed releases only; not a global newswire or earnings calendar",
        )

    def run(self, action: str, venue: str, symbol: str, frame: str) -> dict[str, Any]:
        if (
            venue not in VENUES
            or symbol not in {f"{base}-{VENUES[venue]}" for base in BASES}
            or frame not in FRAMES
        ):
            raise ValueError("Unsupported observation selection")
        result: dict[str, Any] = dict(
            version=VERSION,
            venue=venue,
            symbol=symbol,
            quote_currency=VENUES[venue],
            generated_at=datetime.now(UTC).isoformat(),
            errors={},
        )
        if action == "chart":
            from pocket_alpha.portable.charting import bundle

            try:
                result.update(bundle(self, venue, symbol, frame))
                result["errors"].update(result.pop("chart_errors"))
            except Exception:
                result.update(history=None, chart=None)
                result["errors"]["chart"] = "Chart source unavailable; no substitute analytics"
            result["generated_at"] = datetime.now(UTC).isoformat()
            return result
        tasks: dict[str, Callable[[], Any]]
        if action == "snapshot":
            tasks = dict(
                stats=lambda: self.stats(venue, symbol),
                ticker=lambda: self.ticker(venue, symbol),
                book=lambda: self.book(venue, symbol),
            )
        elif action == "overview":
            tasks = {base: partial(self.stats, venue, f"{base}-{VENUES[venue]}") for base in BASES}
        elif action == "history":
            tasks = dict(history=lambda: self.history(venue, symbol, frame))
        elif action == "reference":
            tasks = dict(reference=self.reference)
        elif action == "news":
            tasks = dict(news=self.news)
        else:
            raise ValueError("Unsupported observation action")
        with localcontext(Context(prec=80)):
            for key, task in tasks.items():
                try:
                    result[key] = task()
                except Exception:
                    result[key] = None
                    result["errors"][key] = "Source unavailable or malformed; no substitute data"
        return result


def dispatch(request_json: str) -> str:
    if len(request_json) > 2048:
        raise ValueError("Observation request budget exceeded")
    request = json.loads(request_json)
    return json.dumps(
        Observations().run(
            request.get("action", "snapshot"),
            request.get("venue", "coinbase"),
            request.get("symbol", "BTC-EUR"),
            request.get("timeframe", "1h"),
        ),
        allow_nan=False,
    )
