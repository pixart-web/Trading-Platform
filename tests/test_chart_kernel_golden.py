"""Frozen synthetic outputs captured from the pre-extraction v1 backend."""

import json
from pathlib import Path

from pocket_alpha.domain.market import Candle, CandleQuery
from pocket_alpha.intelligence.structure.models import StructureSpec
from pocket_alpha.intelligence.structure.service import _calculate as structure
from pocket_alpha.intelligence.technical.models import IndicatorKind, IndicatorSpec
from pocket_alpha.intelligence.technical.service import _calculate
from pocket_alpha.market_data.quality import FreshnessPolicy


def test_pre_extraction_outputs_remain_exactly_identical() -> None:
    original = json.loads(
        (Path(__file__).parent / "fixtures/chart-kernel-golden-v1.json").read_text()
    )
    bars = tuple(Candle.model_validate(row) for row in original["candles"])
    query = CandleQuery(
        market_id=bars[0].market_id,
        timeframe=bars[0].timeframe,
        start=bars[0].open_time,
        end=bars[-1].close_time,
    )
    policy = FreshnessPolicy(max_age=None)
    assert [
        s.model_dump(mode="json")
        for s in _calculate(
            bars, query, policy, tuple(IndicatorSpec(kind=k) for k in IndicatorKind)
        )
    ] == original["technical"]
    assert [
        s.model_dump(mode="json") for s in structure(bars, query, policy, StructureSpec())
    ] == original["structure"]
