"""Synthetic end-to-end fixture from the existing Python PAPER/risk implementation."""

import json
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from uuid import UUID

from pocket_alpha.desktop.config import configuration
from pocket_alpha.desktop.engine import DesktopPaperEngine
from pocket_alpha.portable.intelligence import forecast


def history() -> list[dict[str, str]]:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    received = start + timedelta(hours=121, seconds=1)
    return [
        dict(
            market_id="BTC-EUR",
            timeframe="1h",
            source="coinbase-exchange-public",
            open_time=(start + timedelta(hours=i)).isoformat(),
            close_time=(start + timedelta(hours=i + 1)).isoformat(),
            received_at=received.isoformat(),
            open=str(D(100) + D(i) / 2),
            close=str(D(100) + D(i) / 2 + D(i % 3) / 100),
            high=str(D(101) + D(i) / 2),
            low=str(D(99) + D(i) / 2),
            volume="100",
        )
        for i in range(121)
    ]


def generate() -> str:
    bars = history()
    at = bars[-1]["received_at"]
    config = configuration(
        "BTC-EUR", "50", "0.00000001", "1", datetime.fromisoformat(bars[-1]["open_time"])
    )
    engine = DesktopPaperEngine(UUID(int=2031), config, datetime.fromisoformat(at), bars)
    f = forecast(bars, at, "BTC-EUR")
    events = []
    record = engine.observe(bars, at)
    assert record and record["intents"]
    quantity = record["intents"][0]["quantity"]
    events.append(dict(bar=bars[-1], at=at, order=quantity))
    for _i in (1, 2):
        previous = dict(bars[-1])
        opened = datetime.fromisoformat(previous["open_time"]) + timedelta(hours=1)
        previous.update(
            open_time=opened.isoformat(),
            close_time=(opened + timedelta(hours=1)).isoformat(),
            received_at=(opened + timedelta(hours=1, seconds=1)).isoformat(),
        )
        bars.append(previous)
        engine.observe(bars, previous["received_at"])
        events.append(dict(bar=previous, at=previous["received_at"], order=None))
    state = engine.state()
    assert state.fills
    return (
        json.dumps(
            dict(
                origin="SYNTHETIC_ENGINEERING_FIXTURE",
                history=history(),
                forecast={
                    k: v
                    for k, v in f.items()
                    if k
                    in {
                        "status",
                        "calibration",
                        "model_version",
                        "expected_return",
                        "expected_low",
                        "expected_high",
                        "probabilities",
                    }
                },
                events=events,
                quantity=quantity,
                expected=dict(
                    cash=str(state.portfolio.cash),
                    quantity=str(state.portfolio.quantity),
                    basis=str(state.portfolio.cost_basis),
                    fees=str(state.total_fees),
                    realized=str(state.realized_pnl),
                ),
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    value = generate()
    for path in [
        Path("android/app/src/androidTest/assets/operational-paper-golden.json"),
        Path("android/app/src/test/resources/operational-paper-golden.json"),
    ]:
        if "--check" in sys.argv:
            if path.read_text() != value:
                raise SystemExit("Stale operational PAPER fixture")
        else:
            path.write_text(value)
