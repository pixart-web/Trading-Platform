"""Existing structure v1 state machine, now shared with all chart hosts."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from pocket_alpha.portable.technical_kernel import Candle as CandleLike


class SwingKind(StrEnum):
    HIGH = "HIGH"
    LOW = "LOW"


class SwingRelation(StrEnum):
    FIRST = "FIRST"
    HH = "HH"
    LH = "LH"
    HL = "HL"
    LL = "LL"
    EQUAL = "EQUAL"


class Direction(StrEnum):
    UP = "UP"
    DOWN = "DOWN"


class StructureState(StrEnum):
    NEUTRAL = "NEUTRAL"
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    TRANSITIONING = "TRANSITIONING"


class StructureReason(StrEnum):
    INSUFFICIENT_SWINGS = "INSUFFICIENT_SWINGS"
    HIGHER_HIGHS_AND_LOWS = "HIGHER_HIGHS_AND_LOWS"
    LOWER_HIGHS_AND_LOWS = "LOWER_HIGHS_AND_LOWS"
    MIXED_OR_EQUAL_SWINGS = "MIXED_OR_EQUAL_SWINGS"
    INITIAL_BREAK = "INITIAL_BREAK"
    TREND_CONTINUATION = "TREND_CONTINUATION"
    STRUCTURAL_FAILURE = "STRUCTURAL_FAILURE"
    REVERSAL_CONFIRMED = "REVERSAL_CONFIRMED"


class BreakKind(StrEnum):
    INITIAL_BREAK = "INITIAL_BREAK"
    BOS = "BOS"
    CHOCH = "CHOCH"


@dataclass(frozen=True)
class SwingPoint:
    kind: SwingKind
    relation: SwingRelation
    price: Decimal
    pivot_open: datetime
    confirmed_on: datetime
    available_at: datetime
    window_start: datetime
    previous_pivot_open: datetime | None
    previous_price: Decimal | None


@dataclass(frozen=True)
class StructureBreak:
    kind: BreakKind
    direction: Direction
    level: SwingPoint
    bar_open: datetime
    bar_close: datetime
    available_at: datetime
    previous_close: Decimal
    close: Decimal
    prior_bias: Direction | None
    reason: StructureReason


@dataclass(frozen=True)
class StructureFrame:
    bar_open: datetime
    bar_close: datetime
    available_at: datetime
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


def _relation(kind: SwingKind, candle: CandleLike, previous: SwingPoint | None) -> SwingRelation:
    price = candle.high if kind == SwingKind.HIGH else candle.low
    if previous is None:
        return SwingRelation.FIRST
    if price == previous.price:
        return SwingRelation.EQUAL
    if kind == SwingKind.HIGH:
        return SwingRelation.HH if price > previous.price else SwingRelation.LH
    return SwingRelation.HL if price > previous.price else SwingRelation.LL


def _state(direction: Direction) -> StructureState:
    return StructureState.BULLISH if direction == Direction.UP else StructureState.BEARISH


def states(
    candles: Sequence[CandleLike], left_bars: int = 2, right_bars: int = 2
) -> tuple[StructureFrame, ...]:
    """Existing strict-confirmation / close-cross algorithm, no provenance or I/O."""
    result: list[StructureFrame] = []
    high: SwingPoint | None = None
    low: SwingPoint | None = None
    high_consumed = low_consumed = False
    bias: Direction | None = None
    pending: Direction | None = None
    state = StructureState.NEUTRAL
    reason = StructureReason.INSUFFICIENT_SWINGS
    available = datetime.min.replace(tzinfo=UTC)
    for i, candle in enumerate(candles):
        available = max(available, candle.received_at)
        events: list[StructureBreak] = []
        # Only levels known BEFORE this bar are eligible. Wicks and touches do not break.
        if i:
            previous_close = candles[i - 1].close
            for direction, level, consumed in (
                (Direction.UP, high, high_consumed),
                (Direction.DOWN, low, low_consumed),
            ):
                if level is None or consumed:
                    continue
                crossed = (
                    previous_close <= level.price < candle.close
                    if direction == Direction.UP
                    else previous_close >= level.price > candle.close
                )
                if not crossed:
                    continue
                prior_bias = bias
                if bias is None:
                    kind, reason = BreakKind.INITIAL_BREAK, StructureReason.INITIAL_BREAK
                    bias, pending, state = direction, None, _state(direction)
                elif direction == bias:
                    kind, reason = BreakKind.BOS, StructureReason.TREND_CONTINUATION
                    pending, state = None, _state(direction)
                elif pending == direction:
                    kind, reason = BreakKind.BOS, StructureReason.REVERSAL_CONFIRMED
                    bias, pending, state = direction, None, _state(direction)
                else:
                    kind, reason = BreakKind.CHOCH, StructureReason.STRUCTURAL_FAILURE
                    pending, state = direction, StructureState.TRANSITIONING
                events.append(
                    StructureBreak(
                        kind=kind,
                        direction=direction,
                        level=level,
                        bar_open=candle.open_time,
                        bar_close=candle.close_time,
                        available_at=available,
                        previous_close=previous_close,
                        close=candle.close,
                        prior_bias=prior_bias,
                        reason=reason,
                    )
                )
                if direction == Direction.UP:
                    high_consumed = True
                else:
                    low_consumed = True

        confirmed: list[SwingPoint] = []
        pivot_index = i - right_bars
        if pivot_index >= left_bars:
            pivot = candles[pivot_index]
            window_start = pivot_index - left_bars
            neighbors = (*candles[window_start:pivot_index], *candles[pivot_index + 1 : i + 1])
            for swing_kind, previous in ((SwingKind.HIGH, high), (SwingKind.LOW, low)):
                qualifies = (
                    all(pivot.high > c.high for c in neighbors)
                    if swing_kind == SwingKind.HIGH
                    else all(pivot.low < c.low for c in neighbors)
                )
                if not qualifies:
                    continue
                point = SwingPoint(
                    kind=swing_kind,
                    relation=_relation(swing_kind, pivot, previous),
                    price=pivot.high if swing_kind == SwingKind.HIGH else pivot.low,
                    pivot_open=pivot.open_time,
                    confirmed_on=candle.open_time,
                    available_at=available,
                    window_start=candles[window_start].open_time,
                    previous_pivot_open=previous.pivot_open if previous else None,
                    previous_price=previous.price if previous else None,
                )
                confirmed.append(point)
                if swing_kind == SwingKind.HIGH:
                    high, high_consumed = point, False
                else:
                    low, low_consumed = point, False

        # Event evidence wins on its bar; unresolved CHOCH stays transitioning.
        if confirmed and not events and pending is None:
            pair = (high.relation if high else None, low.relation if low else None)
            proposed = (
                Direction.UP
                if pair == (SwingRelation.HH, SwingRelation.HL)
                else Direction.DOWN
                if pair == (SwingRelation.LH, SwingRelation.LL)
                else None
            )
            if proposed is not None:
                if bias is None or bias == proposed:
                    bias, state = proposed, _state(proposed)
                    reason = (
                        StructureReason.HIGHER_HIGHS_AND_LOWS
                        if proposed == Direction.UP
                        else StructureReason.LOWER_HIGHS_AND_LOWS
                    )
                else:
                    state, reason = (
                        StructureState.TRANSITIONING,
                        StructureReason.MIXED_OR_EQUAL_SWINGS,
                    )
            elif (
                high is not None
                and low is not None
                and all(relation != SwingRelation.FIRST for relation in pair)
            ):
                state = StructureState.TRANSITIONING if bias else StructureState.NEUTRAL
                reason = StructureReason.MIXED_OR_EQUAL_SWINGS

        result.append(
            StructureFrame(
                bar_open=candle.open_time,
                bar_close=candle.close_time,
                available_at=available,
                state=state,
                bias=bias,
                pending_reversal=pending,
                reason=reason,
                last_high=high,
                last_low=low,
                high_consumed=high_consumed,
                low_consumed=low_consumed,
                confirmed_swings=tuple(confirmed),
                breaks=tuple(events),
            )
        )
    return tuple(result)
