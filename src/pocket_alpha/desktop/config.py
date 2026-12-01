import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path

from pocket_alpha.backtesting.models import CostPolicy, RiskPolicy, RunConfig
from pocket_alpha.domain.market import Market, Venue
from pocket_alpha.domain.models import Asset, AssetType, ForecastHorizon, Timeframe
from pocket_alpha.intelligence.technical.models import IndicatorKind, IndicatorSpec
from pocket_alpha.market_data.providers import ProviderMapping
from pocket_alpha.paper_trading.models import PaperConfig
from pocket_alpha.portable.intelligence import MODEL_VERSION
from pocket_alpha.strategies.models import AllocationPolicy, StrategyDefinition, TrendParameters


def definition(market: str) -> StrategyDefinition:
    return StrategyDefinition(
        version="paper-drift-trend-1",
        model_version=MODEL_VERSION,
        market_id=market,
        asset_id=market.split("-")[0],
        source="coinbase-exchange",
        timeframe=Timeframe.H1,
        horizon=ForecastHorizon.H4,
        parameters=TrendParameters(
            fast_period=20,
            slow_period=50,
            minimum_trend_fraction=D("0.001"),
            minimum_expected_return=D("0.001"),
            invalidation_fraction=D("0.10"),
        ),
        allocation=AllocationPolicy(
            version="conservative-paper-2",
            target_exposure_fraction=D("0.10"),
            cash_buffer_fraction=D("0.20"),
            maximum_proposal_notional=D(100),
        ),
        maximum_data_age_seconds=7200,
    )


def configuration(
    market: str, capital: str, step: str, minimum: str, start: datetime
) -> PaperConfig:
    strategy = definition(market)
    build_info = Path(getattr(sys, "_MEIPASS", Path(__file__).parents[3])) / "build-info.json"
    if build_info.exists():
        build = json.loads(build_info.read_text())
        code, revision = build["code_tree_hash"], build["revision"]
    else:
        from pocket_alpha.backtesting.inputs import current_code_hash

        code = current_code_hash()
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).parents[3], text=True
        ).strip()

    environment = platform.python_version() + "/" + platform.machine()
    run = RunConfig(
        strategy=strategy.identity(),
        costs=CostPolicy(
            version="public-assumptions-2",
            fee_bps=D(10),
            spread_bps=D(10),
            slippage_bps=D(5),
            impact_bps_at_capacity=D(5),
            maximum_price_deviation_fraction=D("0.05"),
            participation=D("0.01"),
            latency_seconds=0,
            order_lifetime_seconds=10800,
            quantity_step=D(step),
            minimum_quantity=D(step),
            minimum_notional=D(minimum),
        ),
        risk=RiskPolicy(
            version="paper-conservative-2",
            maximum_order_notional=D(100),
            maximum_exposure_fraction=D("0.10"),
            maximum_drawdown=D("0.10"),
            maximum_daily_loss=D("0.03"),
            maximum_data_age_seconds=7200,
            maximum_pending_orders=1,
            maximum_spread_bps=D(20),
        ),
        initial_cash=D(capital),
        code_revision=revision,
        code_tree_hash=code,
        maximum_intents=10,
        maximum_history_bars=240,
        environment_hash=hashlib.sha256(environment.encode()).hexdigest(),
        environment_identity=environment,
        random_seed=0,
        feature_specs=(
            IndicatorSpec(kind=IndicatorKind.SMA, period=20),
            IndicatorSpec(kind=IndicatorKind.SMA, period=50),
        ),
        selection_rationale=(
            "User selected EUR spot virtual research experiment; no universe or profitability claim"
        ),
        evaluation_split="RESEARCH",
        annualization_seconds=31536000,
        minimum_ratio_returns=3,
        annual_risk_free_rate=D(0),
        tail_fraction=D("0.05"),
    )
    base, quote = market.split("-")
    return PaperConfig(
        origin="REAL",
        asset=Asset(asset_id=base, symbol=base, name=base, asset_type=AssetType.CRYPTO),
        market=Market(
            market_id=market,
            asset_id=base,
            venue_id="coinbase-exchange",
            symbol=market,
            quote_currency=quote,
        ),
        venue=Venue(venue_id="coinbase-exchange", name="Coinbase Exchange"),
        mapping=ProviderMapping(source="coinbase-exchange", market_id=market, instrument_id=market),
        timeframe=Timeframe.H1,
        start=start,
        run=run,
        maximum_events=10000,
    )
