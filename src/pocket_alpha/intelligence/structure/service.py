"""Trusted backend/provenance adapter for the unchanged shared structure algorithm."""

import hashlib
from collections.abc import Sequence
from dataclasses import asdict

from pocket_alpha.domain.market import Candle, CandleQuery
from pocket_alpha.intelligence.provenance import candle_bytes
from pocket_alpha.intelligence.structure.models import StructureSnapshot, StructureSpec
from pocket_alpha.market_data.quality import FreshnessPolicy
from pocket_alpha.market_data.replay import MarketReplay
from pocket_alpha.portable.structure_kernel import states

DEFAULT_SPEC = StructureSpec()


def _calculate(
    candles: Sequence[Candle], query: CandleQuery, policy: FreshnessPolicy, spec: StructureSpec
) -> tuple[StructureSnapshot, ...]:
    digest = hashlib.sha256(b"pocket-alpha-candle-prefix-v1")
    result = []
    for i, (candle, frame) in enumerate(
        zip(candles, states(candles, spec.left_bars, spec.right_bars), strict=True)
    ):
        digest.update(candle_bytes(candle))
        result.append(
            StructureSnapshot.model_validate(
                dict(
                    spec=spec,
                    market_id=query.market_id,
                    timeframe=query.timeframe,
                    source=candle.source,
                    freshness_policy=policy,
                    input_start=query.start,
                    input_count=i + 1,
                    input_hash=digest.hexdigest(),
                )
                | asdict(frame)
            )
        )
    return tuple(result)


class MarketStructure:
    """Shared historical structure service. Invalid data and dependencies fail closed."""

    def __init__(self, replay: MarketReplay) -> None:
        self.replay = replay

    def analyze(
        self, query: CandleQuery, policy: FreshnessPolicy, spec: StructureSpec = DEFAULT_SPEC
    ) -> tuple[StructureSnapshot, ...]:
        events = self.replay.replay(query, policy)
        candles = tuple(sorted((event.candle for event in events), key=lambda c: c.open_time))
        return _calculate(candles, query, policy, spec)
