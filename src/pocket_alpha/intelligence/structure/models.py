from typing import Literal

from pydantic import Field

from pocket_alpha.domain.market import Identifier, Price, UTCDateTime
from pocket_alpha.domain.models import DomainModel, Timeframe
from pocket_alpha.market_data.quality import FreshnessPolicy
from pocket_alpha.portable.structure_kernel import BreakKind as BreakKind
from pocket_alpha.portable.structure_kernel import Direction as Direction
from pocket_alpha.portable.structure_kernel import StructureReason as StructureReason
from pocket_alpha.portable.structure_kernel import StructureState as StructureState
from pocket_alpha.portable.structure_kernel import SwingKind as SwingKind
from pocket_alpha.portable.structure_kernel import SwingRelation as SwingRelation


class StructureSpec(DomainModel):
    version: Literal["1.0.0"] = "1.0.0"
    left_bars: int = Field(default=2, ge=1, le=100, strict=True)
    right_bars: int = Field(default=2, ge=1, le=100, strict=True)
    pivot_policy: Literal["STRICT"] = "STRICT"
    break_policy: Literal["CLOSE_CROSS"] = "CLOSE_CROSS"


class SwingPoint(DomainModel):
    kind: SwingKind
    relation: SwingRelation
    price: Price
    pivot_open: UTCDateTime
    confirmed_on: UTCDateTime
    available_at: UTCDateTime
    window_start: UTCDateTime
    previous_pivot_open: UTCDateTime | None
    previous_price: Price | None


class StructureBreak(DomainModel):
    kind: BreakKind
    direction: Direction
    level: SwingPoint
    bar_open: UTCDateTime
    bar_close: UTCDateTime
    available_at: UTCDateTime
    previous_close: Price
    close: Price
    prior_bias: Direction | None
    reason: StructureReason


class StructureSnapshot(DomainModel):
    engine_version: Literal["structure-1.0.0"] = "structure-1.0.0"
    spec: StructureSpec
    market_id: Identifier
    timeframe: Timeframe
    source: Identifier
    freshness_policy: FreshnessPolicy
    input_start: UTCDateTime
    input_count: int = Field(ge=1, le=10000)
    input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    bar_open: UTCDateTime
    bar_close: UTCDateTime
    available_at: UTCDateTime
    state: StructureState
    bias: Direction | None
    pending_reversal: Direction | None
    reason: StructureReason
    last_high: SwingPoint | None
    last_low: SwingPoint | None
    high_consumed: bool
    low_consumed: bool
    confirmed_swings: tuple[SwingPoint, ...]
    breaks: tuple[StructureBreak, ...]
