"""Synthetic causal visual-read-model tests; no network, orders or fake production forecasts."""

import json
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

import pytest

from pocket_alpha.portable.charting import analyze, annotation_projection
from pocket_alpha.portable.intelligence import forecast


def history() -> list[dict[str, Any]]:
    original = json.loads(
        (Path(__file__).parent / "fixtures/chart-kernel-golden-v1.json").read_text()
    )
    rows: list[dict[str, Any]] = original["candles"]
    return rows


def test_shared_chart_values_and_prefix_confirmation() -> None:
    rows = history()
    at = "2026-02-01T00:00:00Z"
    value = analyze(rows, "synthetic:CHART", "1h", "synthetic-chart-golden", at)
    prefix = analyze(rows[:60], "synthetic:CHART", "1h", "synthetic-chart-golden", at)
    for series, previous in zip(value["indicators"], prefix["indicators"], strict=True):
        assert series["points"][:60] == previous["points"]
    for point in value["pivots"]:
        assert datetime.fromisoformat(point["confirmed_on"]) >= datetime.fromisoformat(
            point["pivot_open"]
        ) + timedelta(hours=2)
        assert datetime.fromisoformat(point["available_at"]) >= datetime.fromisoformat(
            point["confirmed_on"]
        ) + timedelta(hours=1)
    sma = next(s for s in value["indicators"] if s["kind"] == "SMA")
    assert sma["points"][18]["features"][0]["value"] is None
    assert (
        Decimal(sma["points"][19]["features"][0]["value"])
        == sum(Decimal(r["close"]) for r in rows[:20]) / 20
    )


@pytest.mark.parametrize(
    "kind", ["gap", "duplicate", "wrong-source", "future-receipt", "invalid-ohlc"]
)
def test_chart_rejects_bad_data_instead_of_filling(kind: str) -> None:
    rows = history()
    if kind == "gap":
        rows.pop(20)
    elif kind == "duplicate":
        rows[20] = rows[19]
    elif kind == "wrong-source":
        rows[20]["source"] = "other"
    elif kind == "future-receipt":
        rows[20]["received_at"] = "2999-01-01T00:00:00Z"
    else:
        rows[20]["high"] = "1"
    with pytest.raises(ValueError):
        analyze(rows, "synthetic:CHART", "1h", "synthetic-chart-golden", "2026-02-01T00:00:00Z")


def test_ambient_precision_cannot_change_indicators() -> None:
    rows = history()
    expected = analyze(
        rows, "synthetic:CHART", "1h", "synthetic-chart-golden", "2026-02-01T00:00:00Z"
    )
    with localcontext() as context:
        context.prec = 5
        assert (
            analyze(rows, "synthetic:CHART", "1h", "synthetic-chart-golden", "2026-02-01T00:00:00Z")
            == expected
        )


def recorded_forecast() -> dict[str, Any]:
    rows = history()
    for row in rows:
        row.update(market_id="BTC-EUR", source="coinbase-exchange-public", synthetic=False)
    at = rows[-1]["received_at"]
    return forecast(rows, at, "BTC-EUR")


def test_recorded_projection_is_separate_from_chart_resolution_and_immutable() -> None:
    record = recorded_forecast()
    before = json.dumps(record, sort_keys=True)
    assert record["status"] == "AVAILABLE"
    value = json.loads(
        annotation_projection(
            json.dumps(
                dict(
                    market_id="BTC-EUR",
                    source="coinbase-public",
                    as_of="2026-02-01T00:00:00Z",
                    forecast=record,
                    plan={"ENTRY": "100", "EXIT": "110", "STOP_LOSS": "90", "TAKE_PROFIT": "120"},
                )
            )
        )
    )
    assert value["forecast"]["horizon"] == "4H" and value["forecast"]["expired"] is True
    assert value["forecast"]["calibration"] == "UNCALIBRATED"
    assert all(v["origin"] == "MANUAL_PLAN_NOT_ORDER" for v in value["levels"])
    assert json.dumps(record, sort_keys=True) == before
    assert (
        Decimal(value["forecast"]["low"])
        <= Decimal(value["forecast"]["expected"])
        <= Decimal(value["forecast"]["high"])
    )


@pytest.mark.parametrize("bad", ["changed", "different-market", "different-source", "future"])
def test_invalid_record_never_becomes_a_chart_prediction(bad: str) -> None:
    record = recorded_forecast()
    request = dict(
        market_id="BTC-EUR", source="coinbase-public", as_of="2026-02-01T00:00:00Z", forecast=record
    )
    if bad == "changed":
        record["expected_return"] = "0.99"
    elif bad == "different-market":
        request["market_id"] = "ETH-EUR"
    elif bad == "different-source":
        request["source"] = "binance-public"
    else:
        request["as_of"] = "2026-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        annotation_projection(json.dumps(request))


def test_paper_fill_and_manual_plan_are_distinct() -> None:
    value = json.loads(
        annotation_projection(
            json.dumps(
                dict(
                    market_id="BTC-EUR",
                    source="coinbase-public",
                    as_of="2026-02-01T00:00:00Z",
                    plan={"ENTRY": "100"},
                    fills=[
                        dict(
                            id="synthetic-fill",
                            market_id="BTC-EUR",
                            source="coinbase-public",
                            at="2026-01-01T00:00:00Z",
                            side="BUY",
                            price="101.02",
                        )
                    ],
                )
            )
        )
    )
    assert value["forecast"] is None
    assert value["trades"][0]["origin"] == "PAPER_RECORD_NOT_REAL_ORDER"
    assert value["levels"][0]["origin"] == "MANUAL_PLAN_NOT_ORDER"
