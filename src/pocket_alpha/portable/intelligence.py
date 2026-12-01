"""Causal historical-drift research baseline; assumptions are not calibrated accuracy.

This module deliberately depends on the Python standard library only so the *same*
source runs inside Android and macOS. It cannot reach a broker or approve risk.
"""

import hashlib
import json
import math
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext
from typing import Any

MODEL_VERSION = "historical-drift-normal-1"
D = Decimal


def instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("An aware UTC timestamp is required")
    return parsed.astimezone(UTC)


def fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def forecast(history: list[dict[str, Any]], as_of: str, market: str) -> dict[str, Any]:
    """Publish an explicit uncalibrated Gaussian drift forecast from observed H1 returns.

    No retrospective forecast is manufactured from newly downloaded history. Generation
    is the actual receipt/evaluation time; outcomes must be collected separately later.
    Normality, stationarity and square-root-time variance are research assumptions.
    """
    history = json.loads(json.dumps(history, allow_nan=False))
    now = instant(as_of)
    if not 0 < len(history) <= 1000:
        raise ValueError("A bounded observation history is required")
    times = [instant(str(b["close_time"])) for b in history]
    for i, bar in enumerate(history):
        if bar.get("synthetic", False) or bar["market_id"] != market or bar["timeframe"] != "1h":
            raise ValueError("Actual matching H1 market observations are required")
        if bar["source"] != "coinbase-exchange-public":
            raise ValueError("Unsupported observation provenance")
        received = instant(str(bar["received_at"]))
        if not times[i] <= received <= now:
            raise ValueError("Future observation or invalid receipt")
        if i and times[i] - times[i - 1] != timedelta(hours=1):
            raise ValueError("Missing or duplicate native intervals")
    payload: dict[str, Any] = {
        "schema": "portable-forecast-1",
        "model_version": MODEL_VERSION,
        "market_id": market,
        "source": "coinbase-exchange-public",
        "timeframe": "1h",
        "horizon": "4H",
        "generated_at": now.isoformat(),
        "expires_at": (now + timedelta(hours=4)).isoformat(),
        "input_hash": fingerprint(history[-121:]),
        "evidence": history[-121:],
        "calibration": "UNCALIBRATED",
        "status": "UNAVAILABLE",
        "reason": None,
    }
    with localcontext(Context(prec=50, rounding=ROUND_HALF_EVEN)):
        prices = [D(str(b["close"])) for b in history]
        if any(not p.is_finite() or p <= 0 or len(str(p)) > 128 for p in prices):
            raise ValueError("Invalid market price")
        payload["reference_price"] = str(prices[-1])
        if now - times[-1] > timedelta(hours=2):
            payload["reason"] = "STALE_DATA"
        elif len(prices) < 60:
            payload["reason"] = "INSUFFICIENT_HISTORY"
        else:
            returns = (
                [(b / a - 1) for a, b in zip(prices[-121:-1], prices[-120:], strict=True)]
                if len(prices) >= 121
                else [b / a - 1 for a, b in zip(prices[:-1], prices[1:], strict=True)]
            )
            mean = sum(returns, D(0)) / len(returns)
            variance = sum(((r - mean) ** 2 for r in returns), D(0)) / len(returns)
            if variance <= D("1e-16"):
                payload["reason"] = "INSUFFICIENT_VARIATION"
            else:
                expected = mean * 4
                sigma = (variance * 4).sqrt()
                if abs(expected) > D("0.5") or sigma > D("0.5"):
                    payload["reason"] = "EXTREME_MODEL_INPUT"
                else:
                    threshold = D("0.005")

                    def cdf(x: Decimal) -> Decimal:
                        # Only the distribution integral uses binary libm. Financial arithmetic
                        # stays Decimal. Probabilities publish at 12 places, uncalibrated.
                        return D(str((1 + math.erf(float(x) / math.sqrt(2))) / 2))

                    down = cdf((-threshold - expected) / sigma).quantize(D("1e-12"))
                    up = (1 - cdf((threshold - expected) / sigma)).quantize(D("1e-12"))
                    neutral = 1 - up - down
                    payload.update(
                        status="AVAILABLE",
                        expected_return=str(expected.quantize(D("1e-24"))),
                        expected_low=str(max(D("-1"), expected - 2 * sigma).quantize(D("1e-24"))),
                        expected_high=str((expected + 2 * sigma).quantize(D("1e-24"))),
                        probabilities={"UP": str(up), "DOWN": str(down), "RANGE": str(neutral)},
                        assumptions=(
                            "Gaussian stationary H1 returns; four-step drift/variance; "
                            "not empirically calibrated"
                        ),
                    )
    payload["forecast_id"] = fingerprint(payload)
    return payload


def forecast_json(history_json: str, as_of: str, market: str) -> str:
    if len(history_json) > 2 * 1024 * 1024:
        raise ValueError("Observation payload exceeds budget")
    history = json.loads(history_json)
    if not isinstance(history, list):
        raise ValueError("Observation history must be a list")
    return json.dumps(forecast(history, as_of, market), sort_keys=True, separators=(",", ":"))


def outcome(
    prediction: dict[str, Any], observation: dict[str, Any], evaluated_at: str
) -> dict[str, Any]:
    """Separate post-expiry observation; never mutate or re-date a prediction."""
    identity = prediction.get("forecast_id")
    if identity != fingerprint({k: v for k, v in prediction.items() if k != "forecast_id"}):
        raise ValueError("Forecast integrity mismatch")
    if prediction.get("status") != "AVAILABLE":
        raise ValueError("An unavailable forecast cannot have an outcome")
    if (
        observation.get("synthetic", False)
        or observation["market_id"] != prediction["market_id"]
        or observation["source"] != prediction["source"]
    ):
        raise ValueError("Outcome observation provenance mismatch")
    closed, received, now = (
        instant(str(observation["close_time"])),
        instant(str(observation["received_at"])),
        instant(evaluated_at),
    )
    if not instant(prediction["expires_at"]) <= closed <= received <= now:
        raise ValueError("Outcome cannot precede expiry or use future data")
    with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
        price, reference = D(str(observation["close"])), D(prediction["reference_price"])
        if not price.is_finite() or price <= 0:
            raise ValueError("Invalid observed price")
        actual = price / reference - 1
        direction = "UP" if actual > D("0.005") else "DOWN" if actual < D("-0.005") else "RANGE"
        brier = sum(
            (
                (D(p) - int(name == direction)) ** 2
                for name, p in prediction["probabilities"].items()
            ),
            D(0),
        )
        return dict(
            kind="OUTCOME",
            forecast_id=identity,
            model_version=prediction["model_version"],
            at=now.isoformat(),
            observed_end=closed.isoformat(),
            price=str(price),
            actual_return=str(actual),
            actual_direction=direction,
            brier_score=str(brier),
            calibration="UNCALIBRATED",
        )


def outcome_json(prediction_json: str, observation_json: str, evaluated_at: str) -> str:
    if len(prediction_json) > 60000 or len(observation_json) > 4096:
        raise ValueError("Outcome input budget exceeded")
    return json.dumps(
        outcome(json.loads(prediction_json), json.loads(observation_json), evaluated_at),
        sort_keys=True,
        separators=(",", ":"),
    )
