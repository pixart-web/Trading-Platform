"""Synthetic mechanical qualification only; never actual market performance."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from uuid import uuid4

import pytest
from cryptography.exceptions import InvalidTag

from pocket_alpha.desktop.config import configuration
from pocket_alpha.desktop.engine import DesktopPaperEngine, forecast_artifact
from pocket_alpha.desktop.storage import DesktopStore


def bars(start: datetime, count: int = 121, base: int = 100) -> list[dict[str, object]]:
    received = start + timedelta(hours=count, seconds=1)
    return [
        dict(
            market_id="BTC-EUR",
            timeframe="1h",
            source="coinbase-exchange-public",
            open_time=(start + timedelta(hours=i)).isoformat(),
            close_time=(start + timedelta(hours=i + 1)).isoformat(),
            received_at=received.isoformat(),
            open=str(D(base) + D(i) / 2),
            close=str(D(base) + D(i) / 2 + D(i % 3) / 100),
            high=str(D(base) + D(i) / 2 + 1),
            low=str(D(base) + D(i) / 2 - 1),
            volume="100",
            synthetic=False,
        )
        for i in range(count)
    ]


def test_forecast_contract_and_fifty_euro_risk_approved_future_fill(tmp_path: Path) -> None:
    history = bars(datetime(2026, 1, 1, tzinfo=UTC))
    at = history[-1]["received_at"]
    prediction, artifact = forecast_artifact(history, str(at), "BTC-EUR")
    assert artifact.status == "AVAILABLE" and artifact.probability_calibration == "UNCALIBRATED"
    config = configuration(
        "BTC-EUR", "50", "0.00000001", "1", datetime.fromisoformat(str(history[-1]["open_time"]))
    )
    account = uuid4()
    engine = DesktopPaperEngine(account, config, datetime.fromisoformat(str(at)), history)
    first = engine.observe(history, str(at))
    assert first is not None
    assert engine.strategy.memory.proposal is not None
    assert engine.strategy.memory.proposal.action == "ENTER_LONG"
    assert engine.runtime.sim.pending
    assert engine.state().portfolio.cash == 50
    assert not engine.state().fills
    records = [first]
    for i in (1, 2):
        last = dict(history[-1])
        opened = datetime.fromisoformat(str(history[-1]["open_time"])) + timedelta(hours=i)
        last.update(
            open_time=opened.isoformat(),
            close_time=(opened + timedelta(hours=1)).isoformat(),
            received_at=(opened + timedelta(hours=1, seconds=1)).isoformat(),
        )
        # Only the newest event is consumed by PAPER; forecast quality needs a complete history.
        prefix = history + []
        for j in range(1, i + 1):
            b = dict(history[-1])
            o = datetime.fromisoformat(str(history[-1]["open_time"])) + timedelta(hours=j)
            b.update(
                open_time=o.isoformat(),
                close_time=(o + timedelta(hours=1)).isoformat(),
                received_at=(o + timedelta(hours=1, seconds=1)).isoformat(),
            )
            prefix.append(b)
        event = engine.observe(prefix, str(last["received_at"]))
        assert event is not None
        records.append(event)
    state = engine.state()
    assert state.fills and state.portfolio.quantity > 0
    assert 0 < state.portfolio.cash < 50
    assert all(
        any(
            o.risk_id == f.risk_id and o.state == "APPROVED" and o.at < f.bar_open
            for o in state.orders
        )
        for f in state.fills
    )
    assert not state.live_ready
    store = DesktopStore(tmp_path, key=b"T" * 32)
    namespace = store.create(
        dict(
            account_id=str(account),
            config=config.model_dump(mode="json"),
            created=str(at),
            bootstrap=history,
        )
    )
    for record in records:
        store.append(namespace, record)
    assert store.load(namespace).state() == state
    backup = store.backup(namespace, "synthetic-test-password-123")  # pragma: allowlist secret
    restored = store.restore(backup, "synthetic-test-password-123")  # pragma: allowlist secret
    assert restored != namespace and store.load(restored).state() == state
    with pytest.raises(InvalidTag):
        store.restore(backup, "different-password-123")  # pragma: allowlist secret
    tampered = bytearray(backup)
    tampered[-1] ^= 1
    with pytest.raises(InvalidTag):
        store.restore(bytes(tampered), "synthetic-test-password-123")  # pragma: allowlist secret


def test_pause_cancels_pending_and_gap_never_reconstructs_fills() -> None:
    history = bars(datetime(2026, 1, 1, tzinfo=UTC))
    at = str(history[-1]["received_at"])
    config = configuration(
        "BTC-EUR", "50", "0.00000001", "1", datetime.fromisoformat(str(history[-1]["open_time"]))
    )
    engine = DesktopPaperEngine(uuid4(), config, datetime.fromisoformat(at), history)
    engine.observe(history, at)
    engine.pause(at)
    assert not engine.runtime.sim.pending and not engine.state().fills
    gap = bars(datetime(2026, 1, 5, tzinfo=UTC))
    with pytest.raises(ValueError, match="GAP"):
        engine.observe(gap, str(gap[-1]["received_at"]))
    engine.rebase(gap, str(gap[-1]["received_at"]))
    engine.observe(gap, str(gap[-1]["received_at"]))
    assert not engine.state().fills


def test_manual_orders_use_risk_and_survive_replay(tmp_path: Path) -> None:
    from pocket_alpha.desktop.engine import canonical_bar
    from pocket_alpha.paper_trading.models import PaperInput

    history = bars(datetime(2026, 1, 1, tzinfo=UTC))
    at = str(history[-1]["received_at"])
    config = configuration(
        "BTC-EUR", "50", "0.00000001", "1", datetime.fromisoformat(str(history[-1]["open_time"]))
    )
    account = uuid4()
    engine = DesktopPaperEngine(account, config, datetime.fromisoformat(at), history)
    record = engine.process(
        PaperInput(
            event_id=uuid4(),
            at=datetime.fromisoformat(at),
            kind="CANDLE",
            candle=canonical_bar(history[-1]),
        ),
        evaluate_strategy=False,
    )
    assert engine.strategy.memory.proposal is None
    manual = engine.manual("BUY", "0.01", at)
    assert any(o.state == "APPROVED" for o in engine.state().orders)
    assert engine.state().orders[-1].state == "ACKNOWLEDGED"
    assert not engine.state().fills
    store = DesktopStore(tmp_path, key=b"M" * 32)
    namespace = store.create(
        dict(
            account_id=str(account),
            config=config.model_dump(mode="json"),
            created=at,
            bootstrap=history,
        )
    )
    store.append(namespace, record)
    store.append(namespace, manual)
    assert store.load(namespace).state() == engine.state()
    paused = engine.pause(at)
    store.append(namespace, paused)
    with pytest.raises(ValueError, match="Fresh reconciled"):
        engine.manual("BUY", "100", at)
    assert not engine.state().pending and not engine.state().fills


def test_keychain_wait_is_bounded_and_never_replaces_existing_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess
    import sys

    from pocket_alpha.desktop.storage import device_key

    (tmp_path / "keychain").touch()
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    def denied(args: list[str], **kwargs: object) -> bytes:
        assert kwargs["timeout"] == 30
        raise subprocess.TimeoutExpired(args, 30)

    monkeypatch.setattr(subprocess, "check_output", denied)
    with pytest.raises(RuntimeError, match="Existing data/key are preserved"):
        device_key()
