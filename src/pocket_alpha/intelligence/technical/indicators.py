"""Backend adapter for the unchanged shared v1 numerical kernel."""

from collections.abc import Sequence
from dataclasses import asdict
from decimal import Decimal

from pocket_alpha.domain.market import Candle
from pocket_alpha.intelligence.technical.models import FeatureValue, IndicatorSpec
from pocket_alpha.portable.technical_kernel import calculate as shared_calculate
from pocket_alpha.portable.technical_kernel import mean as mean
from pocket_alpha.portable.technical_kernel import smooth as smooth


def calculate(candles: Sequence[Candle], spec: IndicatorSpec) -> list[tuple[FeatureValue, ...]]:
    return [
        tuple(FeatureValue.model_validate(asdict(value)) for value in row)
        for row in shared_calculate(candles, spec)
    ]


def feature(name: str, value: Decimal | None, *, undefined: bool = False) -> FeatureValue:
    from pocket_alpha.portable.technical_kernel import feature as shared_feature

    return FeatureValue.model_validate(asdict(shared_feature(name, value, undefined=undefined)))
