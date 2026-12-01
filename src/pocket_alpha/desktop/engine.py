"""Desktop PAPER adapter: existing simulation/risk/strategy, never a new broker path."""

from datetime import datetime
from decimal import ROUND_HALF_EVEN, Context, localcontext
from decimal import Decimal as D
from typing import Any
from uuid import UUID, uuid4

from pocket_alpha.desktop.config import definition
from pocket_alpha.domain.market import Candle
from pocket_alpha.forecasts.models import Forecast
from pocket_alpha.forecasts.service import canonical_snapshot
from pocket_alpha.paper_trading.engine import PaperRuntime
from pocket_alpha.paper_trading.models import PaperConfig, PaperInput
from pocket_alpha.portable.intelligence import forecast, instant, outcome
from pocket_alpha.strategies.engine import StrategyAdapter


def canonical_bar(bar: dict[str, Any]) -> Candle:
    return Candle.model_validate(
        {k: v for k, v in bar.items() if k != "synthetic"} | {"source": "coinbase-exchange"}
    )


def forecast_artifact(
    bars: list[dict[str, Any]], at: str, market: str
) -> tuple[dict[str, Any], Forecast]:
    f = forecast(bars, at, market)
    now = instant(at)
    evidence = canonical_snapshot(
        "historical-return-model",
        f["model_version"],
        f["input_hash"],
        now,
        {k: v for k, v in f.items() if k != "evidence"},
    )
    common = dict(
        forecast_id=UUID(f["forecast_id"][:32]),
        market_id=market,
        asset_id=market.split("-")[0],
        candle_timeframe="1h",
        horizon="4H",
        generated_at=now,
        expires_at=instant(f["expires_at"]),
        reference_price=f["reference_price"],
        model_version=f["model_version"],
        model_stage="RESEARCH",
        feature_version="technical-1.0.0",
        dataset_hash=f["input_hash"],
        evidence=(evidence,),
    )
    if f["status"] != "AVAILABLE":
        return f, Forecast.model_validate(
            common | dict(status="UNAVAILABLE", unavailable_reason=f["reason"])
        )
    p = f["probabilities"]
    winners = [name for name, value in p.items() if D(value) == max(map(D, p.values()))]
    if len(winners) != 1:
        return f, Forecast.model_validate(
            common | dict(status="UNAVAILABLE", unavailable_reason="AMBIGUOUS_DIRECTION")
        )
    return f, Forecast.model_validate(
        common
        | dict(
            status="AVAILABLE",
            direction=winners[0],
            probabilities=tuple(
                dict(direction=name, probability=p[name]) for name in ("UP", "DOWN", "RANGE")
            ),
            expected_return=f["expected_return"],
            expected_move=max(abs(D(f["expected_low"])), abs(D(f["expected_high"]))),
            range_threshold="0.005",
            expected_low_return=f["expected_low"],
            expected_high_return=f["expected_high"],
            confidence=p[winners[0]],
            probability_calibration="UNCALIBRATED",
        )
    )


class DesktopPaperEngine:
    def __init__(
        self, account: UUID, config: PaperConfig, created: datetime, bootstrap: list[dict[str, Any]]
    ) -> None:
        self.config = config
        self.strategy = StrategyAdapter(definition(config.market.market_id), config.run)
        self.runtime = PaperRuntime(account, config, created, self.strategy.checkpoint())
        self.runtime.history = [canonical_bar(b) for b in bootstrap[:-1]]
        self.decisions: list[dict[str, Any]] = []

    def apply_record(self, record: dict[str, Any]) -> None:
        with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
            return self._apply_record(record)

    def _apply_record(self, record: dict[str, Any]) -> None:
        if record.get("kind") == "MANUAL":
            actual = self.manual(
                record["side"], record["quantity"], record["at"], record["client_id"]
            )
            if actual["state_hash"] != record["state_hash"]:
                raise ValueError("Manual risk/journal mismatch")
            return
        if record.get("kind") == "OBSERVATION_REBASE":
            self.runtime.history = [canonical_bar(b) for b in record["bars"][:-1]]
            self.runtime.next_open = canonical_bar(record["bars"][-1]).open_time
            self.runtime.status = "WAITING_DATA"
            self.runtime.at = instant(record["at"])
            self.runtime.revision += 1
            return
        event = PaperInput.model_validate(record["event"])
        self.runtime.market(event)
        from pocket_alpha.backtesting.models import Intent

        self.runtime.decisions(
            tuple(Intent.model_validate(i) for i in record["intents"]),
            record["checkpoint"],
            record["failure"],
        )
        if self.runtime.state().state_hash != record["state_hash"]:
            raise ValueError("Financial journal reconstruction mismatch")
        if record.get("decision"):
            self.decisions.append(record["decision"])
        self.decisions.extend(record.get("outcomes", []))

    def process(
        self,
        event: PaperInput,
        prediction: dict[str, Any] | None = None,
        evaluate_strategy: bool = True,
    ) -> dict[str, Any]:
        with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
            return self._process(event, prediction, evaluate_strategy)

    def _process(
        self,
        event: PaperInput,
        prediction: dict[str, Any] | None = None,
        evaluate_strategy: bool = True,
    ) -> dict[str, Any]:
        self.runtime.market(event)
        intents, checkpoint, failure = (
            self.runtime.call(self.strategy)
            if evaluate_strategy
            else ((), self.runtime.checkpoint, None)
        )
        self.runtime.decisions(intents, checkpoint, failure)
        proposal = self.strategy.memory.proposal
        decision = dict(
            at=event.at.isoformat(),
            kind=event.kind,
            forecast=prediction,
            proposal=proposal.model_dump(mode="json")
            if proposal and event.kind == "CANDLE" and evaluate_strategy
            else None,
            status=self.runtime.status,
            reason=self.runtime.reason,
        )
        observed = []
        if event.kind == "CANDLE" and event.candle is not None:
            completed = {d.get("forecast_id") for d in self.decisions if d.get("kind") == "OUTCOME"}
            bar = event.candle.model_dump(mode="json") | {"source": "coinbase-exchange-public"}
            for previous in self.decisions[-500:]:
                f = previous.get("forecast")
                if (
                    f
                    and f["status"] == "AVAILABLE"
                    and f["forecast_id"] not in completed
                    and instant(f["expires_at"]) <= event.candle.close_time
                ):
                    observed.append(outcome(f, bar, event.at.isoformat()))
        self.decisions.append(decision)
        self.decisions.extend(observed)
        return dict(
            outcomes=observed,
            event=event.model_dump(mode="json"),
            intents=[i.model_dump(mode="json") for i in intents],
            checkpoint=checkpoint,
            failure=failure,
            decision=decision,
            state_hash=self.runtime.state().state_hash,
        )

    def observe(
        self, bars: list[dict[str, Any]], at: str, evaluate_strategy: bool = True
    ) -> dict[str, Any] | None:
        last = canonical_bar(bars[-1])
        if self.runtime.last and last.open_time <= self.runtime.last.open_time:
            return None
        if self.runtime.next_open != last.open_time:
            raise ValueError("OBSERVATION_GAP: cancel and reconcile before resuming")
        f, artifact = forecast_artifact(bars, at, self.config.market.market_id)
        return self.process(
            PaperInput(
                event_id=uuid4(), at=instant(at), kind="CANDLE", candle=last, forecasts=(artifact,)
            ),
            f,
            evaluate_strategy=evaluate_strategy,
        )

    def pause(self, at: str) -> dict[str, Any]:
        return self.process(
            PaperInput(event_id=uuid4(), at=instant(at), kind="DISCONNECT", reason="OPERATOR_PAUSE")
        )

    def reconcile(self, at: str) -> dict[str, Any]:
        return self.process(
            PaperInput(
                event_id=uuid4(),
                at=instant(at),
                kind="RECONCILE",
                reconciliation_hash=self.state().accounting_hash,
            )
        )

    def kill(self, at: str) -> dict[str, Any]:
        return self.process(PaperInput(event_id=uuid4(), at=instant(at), kind="KILL"))

    def state(self) -> Any:
        with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
            return self.runtime.state()

    def rebase(self, bars: list[dict[str, Any]], at: str) -> dict[str, Any]:
        if self.runtime.sim.pending:
            raise ValueError("Pending orders must be cancelled before observation rebase")
        record = dict(kind="OBSERVATION_REBASE", bars=bars, at=at)
        self.apply_record(record)
        return record

    def manual(
        self, side: str, quantity: str, at: str, client_id: str | None = None
    ) -> dict[str, Any]:
        from pocket_alpha.backtesting.models import Intent

        with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
            if side not in {"BUY", "SELL"}:
                raise ValueError("Only owned spot inventory is supported")
            now = instant(at)
            self.runtime.market(PaperInput(event_id=uuid4(), at=now, kind="HEARTBEAT"))
            if self.runtime.status != "ACTIVE" or self.runtime.last is None:
                raise ValueError("Fresh reconciled observations are required")
            identifier = client_id or "manual:" + str(uuid4())
            intent = Intent(
                client_id=identifier,
                action="BUY" if side == "BUY" else "SELL",
                quantity=D(quantity),
            )
            self.runtime.sim.submit(intent, now, self.runtime.last, self.runtime.last.close_time)
            self.runtime.decisions((), self.runtime.checkpoint, None)
            return dict(
                kind="MANUAL",
                side=side,
                quantity=quantity,
                at=at,
                client_id=identifier,
                state_hash=self.runtime.state().state_hash,
            )
