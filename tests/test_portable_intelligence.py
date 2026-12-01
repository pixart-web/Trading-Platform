from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from pocket_alpha.portable.intelligence import fingerprint, forecast, forecast_json


def observations() -> list[dict[str, object]]:
    start = datetime(2026, 11, 1, tzinfo=UTC)
    received = start + timedelta(hours=121)
    return [
        dict(
            market_id="BTC-EUR",
            timeframe="1h",
            source="coinbase-exchange-public",
            close_time=(start + timedelta(hours=i + 1)).isoformat(),
            received_at=received.isoformat(),
            close=str(Decimal(100) + Decimal(i) / 10 + Decimal(i % 3) / 100),
            synthetic=False,
        )
        for i in range(121)
    ]


def test_shared_forecast_is_causal_uncalibrated_and_reproducible() -> None:
    bars = observations()
    at = str(bars[-1]["received_at"])
    result = forecast(bars, at, "BTC-EUR")
    assert result == forecast(bars, at, "BTC-EUR")
    assert result["status"] == "AVAILABLE"
    assert result["calibration"] == "UNCALIBRATED"
    assert sum(map(Decimal, result["probabilities"].values())) == 1
    assert result["input_hash"] == fingerprint(result["evidence"])
    assert result["forecast_id"] == fingerprint(
        {k: v for k, v in result.items() if k != "forecast_id"}
    )
    assert result["generated_at"] == at
    assert (
        Decimal(result["expected_low"])
        <= Decimal(result["expected_return"])
        <= Decimal(result["expected_high"])
    )
    future = observations()
    future[-1]["received_at"] = "2099-01-01T00:00:00Z"
    with pytest.raises(ValueError, match="Future"):
        forecast(future, at, "BTC-EUR")


@pytest.mark.parametrize("case", ["synthetic", "market", "gap", "negative", "future", "naive"])
def test_invalid_observations_never_generate_forecasts(case: str) -> None:
    bars = observations()
    at = str(bars[-1]["received_at"])
    if case == "synthetic":
        bars[0]["synthetic"] = True
    elif case == "market":
        bars[0]["market_id"] = "ETH-EUR"
    elif case == "gap":
        bars.pop(20)
    elif case == "negative":
        bars[0]["close"] = "-1"
    elif case == "future":
        at = "2025-01-01T00:00:00Z"
    else:
        at = "2026-11-06T01:00:00"
    with pytest.raises(ValueError):
        forecast(bars, at, "BTC-EUR")


def test_warmup_stale_and_constant_inputs_explain_unavailability() -> None:
    bars = observations()
    at = str(bars[-1]["received_at"])
    assert forecast(bars[-10:], at, "BTC-EUR")["reason"] == "INSUFFICIENT_HISTORY"
    assert forecast(bars, "2026-11-07T00:00:00Z", "BTC-EUR")["reason"] == "STALE_DATA"
    for bar in bars:
        bar["close"] = "100"
    assert forecast(bars, at, "BTC-EUR")["reason"] == "INSUFFICIENT_VARIATION"
    with pytest.raises(ValueError):
        forecast_json("x" * (2 * 1024 * 1024 + 1), at, "BTC-EUR")


def test_outcome_is_separate_post_expiry_and_rejects_modified_forecast() -> None:
    from pocket_alpha.portable.intelligence import instant, outcome

    bars = observations()
    at = str(bars[-1]["received_at"])
    prediction = forecast(bars, at, "BTC-EUR")
    original_id = prediction["forecast_id"]
    observed = dict(bars[-1])
    end = instant(prediction["expires_at"]) + timedelta(seconds=1)
    observed.update(close_time=end.isoformat(), received_at=end.isoformat(), close="120")
    result = outcome(prediction, observed, end.isoformat())
    assert result["kind"] == "OUTCOME" and result["forecast_id"] == original_id
    assert prediction["forecast_id"] == original_id and "actual_return" not in prediction
    assert Decimal(result["brier_score"]) >= 0
    before = dict(observed, close_time=at, received_at=at)
    with pytest.raises(ValueError, match="expiry"):
        outcome(prediction, before, at)
    modified = dict(prediction, expected_return="0.99")
    with pytest.raises(ValueError, match="integrity"):
        outcome(modified, observed, end.isoformat())


def test_forecast_does_not_retain_mutable_caller_evidence() -> None:
    bars = observations()
    result = forecast(bars, str(bars[-1]["received_at"]), "BTC-EUR")
    previous = result["evidence"][0]["close"]
    bars[0]["close"] = "999999"
    assert result["evidence"][0]["close"] == previous
