"""AC-1 visual read model over validated observations and shared existing v1 kernels."""

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext
from typing import Any

from pocket_alpha.portable.intelligence import fingerprint, instant
from pocket_alpha.portable.market_observations import FRAMES, decimal
from pocket_alpha.portable.structure_kernel import states
from pocket_alpha.portable.technical_kernel import calculate

VERSION = "advanced-chart-1"


@dataclass(frozen=True)
class Bar:
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    open_time: datetime
    close_time: datetime
    received_at: datetime


@dataclass(frozen=True)
class Spec:
    kind: str
    period: int = 14
    fast_period: int = 12
    slow_period: int = 26
    signal_period: int = 9
    deviations: Decimal = Decimal(2)


def encode(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: encode(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [encode(item) for item in value]
    return value


def bars_checked(
    rows: list[dict[str, Any]], market: str, frame: str, source: str, as_of: str
) -> list[Bar]:
    now = instant(as_of)
    if frame not in FRAMES or not 1 <= len(rows) <= 1000:
        raise ValueError("Unsupported chart history")
    bars: list[Bar] = []
    for row in rows:
        if row["market_id"] != market or row["timeframe"] != frame or row["source"] != source:
            raise ValueError("Chart identity mismatch")
        opening, high, low, close = [decimal(row[key]) for key in ("open", "high", "low", "close")]
        volume = decimal(row["volume"], zero=True, fractional=30)
        start, end, received = [
            instant(row[key]) for key in ("open_time", "close_time", "received_at")
        ]
        if not low <= min(opening, close) <= max(opening, close) <= high:
            raise ValueError("Invalid chart OHLC")
        if end - start != timedelta(seconds=FRAMES[frame]) or not end <= received <= now:
            raise ValueError("Invalid chart timing")
        if bars and start != bars[-1].close_time:
            raise ValueError("Chart analytics unavailable across gaps")
        bars.append(Bar(opening, high, low, close, volume, start, end, received))
    return bars


def patterns(bars: list[Bar]) -> list[dict[str, Any]]:
    result = []
    available = bars[0].received_at
    for i, bar in enumerate(bars):
        available = max(available, bar.received_at)
        width, body = bar.high - bar.low, abs(bar.close - bar.open)
        names = []
        if width and body <= width * Decimal("0.10"):
            names.append("DOJI")
        if (
            body
            and min(bar.open, bar.close) - bar.low >= 2 * body
            and bar.high - max(bar.open, bar.close) <= body
        ):
            names.append("HAMMER_GEOMETRY")
        if i:
            before = bars[i - 1]
            if bar.high < before.high and bar.low > before.low:
                names.append("INSIDE_BAR")
            if (
                before.close < before.open
                and bar.close > bar.open
                and bar.open <= before.close
                and bar.close >= before.open
            ):
                names.append("BULLISH_ENGULFING")
            if (
                before.close > before.open
                and bar.close < bar.open
                and bar.open >= before.close
                and bar.close <= before.open
            ):
                names.append("BEARISH_ENGULFING")
        for name in names:
            result.append(
                dict(kind=name, time=bar.open_time, available_at=available, price=bar.close)
            )
    return result


def analyze(
    rows: list[dict[str, Any]], market: str, frame: str, source: str, as_of: str
) -> dict[str, Any]:
    bars = bars_checked(rows, market, frame, source, as_of)
    with localcontext(Context(prec=50, rounding=ROUND_HALF_EVEN)):
        specs = [
            Spec("SMA", 20),
            Spec("EMA", 20),
            Spec("RSI"),
            Spec("MACD"),
            Spec("ATR"),
            Spec("BOLLINGER", 20),
            Spec("VOLUME", 20),
            Spec("ROC"),
        ]
        available = []
        receipt = bars[0].received_at
        for bar in bars:
            receipt = max(receipt, bar.received_at)
            available.append(receipt)
        indicators = []
        for spec in specs:
            computed = calculate(bars, spec)
            indicators.append(
                dict(
                    kind=spec.kind,
                    parameters=asdict(spec),
                    points=[
                        dict(
                            time=bar.open_time,
                            available_at=available[i],
                            features=[asdict(v) for v in values],
                        )
                        for i, (bar, values) in enumerate(zip(bars, computed, strict=True))
                    ],
                )
            )
        structure = states(bars)
        pivots = [point for item in structure for point in item.confirmed_swings]
        breaks = [event for item in structure for event in item.breaks]
        guides = []
        for kind in ("HIGH", "LOW"):
            points = [p for p in pivots if p.kind == kind]
            for previous, current in zip(points, points[1:], strict=False):
                guides.append(
                    dict(
                        kind=kind,
                        start=previous.confirmed_on,
                        end=current.confirmed_on,
                        first=previous.price,
                        last=current.price,
                        available_at=current.available_at,
                    )
                )
        levels = [
            dict(
                kind="SUPPORT" if point.price <= bars[-1].close else "RESISTANCE",
                pivot_kind=kind,
                price=point.price,
                start=point.confirmed_on,
                end=bars[-1].open_time,
                available_at=max(available),
            )
            for kind, point in [
                ("RESISTANCE", structure[-1].last_high),
                ("SUPPORT", structure[-1].last_low),
            ]
            if point is not None
        ]
        result: dict[str, Any] = encode(
            dict(
                version=VERSION,
                market_id=market,
                timeframe=frame,
                source=source,
                input_hash=fingerprint(rows),
                generated_at=instant(as_of),
                available_at=max(available),
                input_count=len(bars),
                indicators=indicators,
                patterns=patterns(bars),
                pivots=[asdict(p) for p in pivots],
                breaks=[asdict(event) for event in breaks],
                trendlines=guides[-40:],
                levels=levels,
                state=structure[-1].state,
                reason=structure[-1].reason,
            )
        )

        return result


def bundle(observer: Any, venue: str, market: str, frame: str) -> dict[str, Any]:
    history = observer.history(venue, market, frame)
    frames = {frame: history}
    errors = {}
    for compare in ("1h", "1d"):
        if compare not in frames:
            try:
                frames[compare] = observer.history(venue, market, compare)
            except Exception:
                errors[compare] = "SOURCE_UNAVAILABLE"
    cutoff = datetime.now(UTC).isoformat()
    views = []
    for compare in ("1h", "1d"):
        try:
            value = analyze(frames[compare]["candles"], market, compare, f"{venue}-public", cutoff)
            close = instant(frames[compare]["candles"][-1]["close_time"])
            stale = instant(cutoff) - close > timedelta(seconds=2 * FRAMES[compare])
            views.append(
                dict(
                    timeframe=compare,
                    state=value["state"] if not stale else "STALE",
                    last_close=close.isoformat(),
                    available_at=value["available_at"],
                    input_hash=value["input_hash"],
                )
            )
        except Exception:
            views.append(
                dict(
                    timeframe=compare,
                    state="UNAVAILABLE",
                    last_close=None,
                    available_at=None,
                    input_hash=None,
                )
            )
    directions = {row["state"] for row in views}
    agreement = (
        "ALIGNED_UP"
        if directions == {"BULLISH"}
        else "ALIGNED_DOWN"
        if directions == {"BEARISH"}
        else "INCOMPLETE"
        if directions & {"UNAVAILABLE", "STALE"}
        else "OPPOSED"
        if directions == {"BULLISH", "BEARISH"}
        else "MIXED_OR_NEUTRAL"
    )
    try:
        chart = analyze(history["candles"], market, frame, f"{venue}-public", cutoff)
        chart.update(multi_timeframe=dict(as_of=cutoff, agreement=agreement, frames=views))
    except ValueError:
        chart = None
        errors["chart"] = "INVALID_OR_GAPPED_HISTORY"
    return dict(history=history, chart=chart, chart_errors=errors)


def annotation_projection(request_json: str) -> str:
    """Recorded research artifact + explicit manual plan only; never generates predictions."""
    if len(request_json) > 2_000_000:
        raise ValueError("Annotation budget exceeded")
    request = json.loads(request_json)
    market = request["market_id"]
    source = request["source"]
    at = instant(request["as_of"])
    if at > datetime.now(UTC) + timedelta(seconds=5):
        raise ValueError("Future chart projection cutoff")
    forecast = request.get("forecast")
    result: dict[str, Any] = dict(forecast=None, levels=[], trades=[])
    with localcontext(Context(prec=50, rounding=ROUND_HALF_EVEN)):
        for name, value in request.get("plan", {}).items():
            if name not in {"ENTRY", "EXIT", "STOP_LOSS", "TAKE_PROFIT"}:
                raise ValueError("Unknown plan level")
            result["levels"].append(
                dict(kind=name, price=str(decimal(value)), origin="MANUAL_PLAN_NOT_ORDER")
            )
        seen: set[str] = set()
        for fill in request.get("fills", []):
            if (
                len(seen) >= 200
                or fill["id"] in seen
                or fill["market_id"] != market
                or fill["source"] != source
            ):
                raise ValueError("Invalid fill identity")
            seen.add(fill["id"])
            if fill["side"] not in {"BUY", "SELL"} or instant(fill["at"]) > at:
                raise ValueError("Invalid fill side/time")
            result["trades"].append(
                dict(
                    id=fill["id"],
                    time=instant(fill["at"]).isoformat(),
                    price=str(decimal(fill["price"])),
                    side=fill["side"],
                    origin="PAPER_RECORD_NOT_REAL_ORDER",
                )
            )
        if forecast is not None:
            identity = forecast.get("forecast_id")
            if identity != fingerprint({k: v for k, v in forecast.items() if k != "forecast_id"}):
                raise ValueError("Forecast hash mismatch")
            if (
                source not in {"coinbase-public", "coinbase-exchange-public"}
                or forecast["market_id"] != market
                or forecast["source"] != "coinbase-exchange-public"
            ):
                raise ValueError("Forecast market/source mismatch")
            generated, expires = instant(forecast["generated_at"]), instant(forecast["expires_at"])
            if not generated < expires or generated > at or forecast["status"] != "AVAILABLE":
                raise ValueError("Forecast unavailable or future")
            reference = decimal(forecast["reference_price"])
            values = [
                Decimal(forecast[key])
                for key in ("expected_low", "expected_return", "expected_high")
            ]
            if (
                any(not v.is_finite() or abs(v) > 10 for v in values)
                or not values[0] <= values[1] <= values[2]
            ):
                raise ValueError("Invalid forecast interval")
            projected = [max(Decimal(0), reference * (1 + v)) for v in values]
            result["forecast"] = dict(
                forecast_id=identity,
                generated_at=generated.isoformat(),
                expires_at=expires.isoformat(),
                reference=str(reference),
                low=str(projected[0]),
                expected=str(projected[1]),
                high=str(projected[2]),
                horizon=forecast["horizon"],
                calibration="UNCALIBRATED",
                expired=expires < at,
                origin="RECORDED_RESEARCH_HASH_CHECKED_NOT_AUTHENTICATED",
            )
    return json.dumps(result, allow_nan=False)
