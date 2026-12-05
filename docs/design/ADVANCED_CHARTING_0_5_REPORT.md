# Advanced Charting AC-1 / Preview0.5 — completion and qualification

## Scope and assessment

User authorizes incremental block2 Advanced Charting. Baseline fc49bec was clean. Candlesticks,
volume, multiple frames, pan/zoom/crosshair, backend indicators, structure/zones and MTF already
existed; they were retained. This phase connects and completes the visual read model across the
primary public-market web/tablet/macOS experience. No next catalogue block or broker phase starts.

| Requested feature | Existing / newly delivered scope |
|---|---|
| Candlesticks | Existing three-host charts preserved |
| Multiple timeframes | Existing five native public intervals and eight stored-workbench intervals preserved |
| Indicators, SMA/EMA | Existing Python v1 algorithms shared unchanged; new toggles/overlays across hosts, default20 |
| RSI/MACD/ATR | Existing kernels; new oscillator panes, explicit warmup/undefined states |
| Bollinger | Existing population-deviation kernel; new20-bar/2-deviation visual bands |
| Volume analysis | Existing histogram; shared raw/OBV/accumulation-distribution/previous-window relative-volume evidence |
| Support/resistance | Existing backend zone workbench retained; new latest price-relative confirmed pivot levels on native/public charts |
| Trend lines | New confirmation-to-confirmation swing guides; not extrapolated price forecasts or a freehand drawing editor |
| Chart patterns | New versioned doji, hammer geometry, inside bar, bullish/bearish engulfing catalogue; descriptive geometry, not predictive confidence |
| Market structure | Existing strict confirmed HH/HL/LH/LL and close-cross INITIAL_BREAK/BOS/CHOCH now visible |
| Breakouts | Shared existing structure breaks; no unconfirmed pivot or wick-only invented break |
| Momentum | Shared ROC14/momentum and RSI, with exact values in evidence |
| Multi-timeframe | New native-source H1/D1 assessment at common cutoff, explicit divergence/stale/missing; existing general backend service retained |
| Forecast graphics | Existing recorded portable4H research artifacts projected; immutable hash/identity/time validation; no chart-generated forecast |
| Entry/exit/SL/TP | Explicit manual drawing plans on all hosts; actual reconciled macOS PAPER fills and compatible imported PAPER records are distinct |

## Architecture, compatibility and migrations

One shared Python intelligence layer. Existing15-family numerical kernel and strict structure state
machine were extracted to stdlib portable modules; backend Pydantic/replay/quality/provenance adapters
keep existing public contracts and numeric policies. Pre-extraction100-bar/15-family/structure golden
JSON was captured before editing, SHA2560491d34557242e67c7e7dfb9cf12d76950f594d9794a4097db360d513f762f0c.
Exact full-output comparison and the original suites passed after extraction. No numerical convention
or old engine version changed. Enum JSON values remain identical; no pickle compatibility is claimed.

Chart facade validates source/market/frame, OHLC, exact Decimal values, UTC close/receipt/cutoff,
ordered contiguous intervals and resource bounds. Gaps suppress analytics without filling them.
Decimal50 half-even matches the original kernels. Latest guides use price-relative roles at the
assessment, not a reconstruction of past role flips. Indicator history is an explicit retrospective
reconstruction known at actual receipt; it is not proof of historical as-traded availability.
Pivots/break markers use confirmation bars. Independent H1/D1 data are never resampled or confused
with forecast horizon. Renderer floats serve only coordinates/labels; original series remain strings.

A GET chart action composes existing public observations; a bounded POST only projects chart records
and manual plans, no persistence/order authority. Next keeps authentication, fixed upstream path,
custom same-site header and2MB projection limit. Android calls the same Python; Tk renders its data.
Recorded forecasts preserve generation/expiry/hash and UNCALIBRATED status. Model bounds are not
validated confidence. Imports are hash-checked self-consistency, not independent source authentication.
Native/macOS can consume selected journal forecasts; JSON transfer avoids inventing missing records.

No database, journal, encryption-key, backup or financial schema migration; no dependency added.
PAPER strategy/execution/risk/economic policies unchanged. Monetary calculations remain in Python/
existing financial authority, not new JS/Kotlin/Tk intelligence. Real execution stays disabled.
Existing app/bundle identity preserved; version0.5/build6. Rollback preserves all persisted data.

## Checks observed locally

- ruff check ., ruff format --check ., mypy . passed303 source files.
- Full pytest1169 passed,233 skipped,2 deprecation warnings in30.48s; service integration in final CI.
- New advanced causal/projection/golden tests14 passed: exact legacy outputs, prefix invariance,
  confirmations, Decimal-context independence, invalid OHLC/gaps/source/timestamps, immutable/tampered/
  mismatched/future forecasts and manual-plan/PAPER distinctions.
- Frontend lint/types/build passed,82 unit tests and23 existing browser regressions passed.
- Playwright CLI actual public chart: all indicator toggles, trend/pattern/structure layers, MTF,
  manual ENTRY/SL/TP projection and390px no-horizontal-overflow passed. Chart rendering visually
  inspected; pattern labels shortened after all-layers inspection to avoid text overlap. Original
  exact evidence remains available. Expected503 resource error is the isolated preview's deliberately
  unavailable live-control backend; no real control plane or order readiness is inferred.
- Android Gradle unit/build/lint passed. Embedded shared v1 SMA/warmup and three-venue normalization,
  actual Binance chart/RSI UI passed2/2 on isolated ARM64 API36 emulator. Physical Redmi unexecuted.
- Tk actual public source loaded, every layer drew, H1/D1 and manual levels passed in disposable store.
  Package and final-source CI/signature/download checks accompany the distribution manifest.

## Financial, security and economic limitations

No forecasts, probabilities, confidence, prices, fills or P&L are manufactured for a chart. Missing
journal evidence stays missing. No freehand drawing persistence, universal pattern catalogue,
arbitrary MTF calendar policy, corporate-action-adjusted equities, full13-horizon forecast overlay
adapter or operational global data feed is claimed. Current forecast adapter is portable recorded4H;
other backend models/horizons require explicit record adapters. Current MTF panel is H1/D1.
Native Android's existing ledger lacks first-class fill-price records; it does not infer executed
fills from approvals or position changes. Imported compatible PAPER records can be visualized and
remain labelled; manual plans are never fills. Stop/target drawings cannot approve or place orders.

The existing stored-history workbench keeps its zones and quality gates; the expanded advanced view
is on the primary public-market workspace. Confirmed-level guides are not the full backend zone
clustering/strength history. Daily/public market feed coverage limitations from0.4 remain.
Patterns/structure/MTF agreement are descriptive and uncalibrated. Mechanical correctness and a
real-source smoke are not economic validation. No strategy profitability or real trading acceptance.

Imports are bounded JSON, no executable code, arbitrary network URL, secrets or broker methods.
Privileged coherent hash rewriting is not cryptographically prevented. Interactive SAF/file-dialog,
Gatekeeper/Keychain acceptance on another physical device, accessibility and endurance remain open.
Next phase is broader source/record adapters and qualification, or the user's next authorized block;
it is not started. Complete final results and installer origin are in release DISTRIBUTION.json.

## Complete changed-file list

- `.github/workflows/ci.yml`
- `android/app/build.gradle.kts`
- `android/app/src/androidTest/java/pt/pocketalpha/MarketObservationAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/MarketObservationUiAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/PublicWorkspaceAndroidTest.kt`
- `android/app/src/main/java/pt/pocketalpha/feature/AdvancedChart.kt`
- `android/app/src/main/java/pt/pocketalpha/feature/Charts.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/LocalWorkspaceScreen.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/MarketObservationWorkspace.kt`
- `android/app/src/main/res/values/strings.xml`
- `desktop/build_macos.py`
- `docs/design/ADVANCED_CHARTING_0_5_DESIGN.md`
- `docs/design/ADVANCED_CHARTING_0_5_REPORT.md`
- `docs/tablet/IMPORT_AUDIT.json`
- `frontend/app/api/chart-annotations/route.ts`
- `frontend/app/investment.css`
- `frontend/components/application-shell.tsx`
- `frontend/components/chart-annotation-controls.tsx`
- `frontend/components/market-intelligence.tsx`
- `frontend/components/price-chart.tsx`
- `frontend/lib/charting.ts`
- `frontend/lib/observations.ts`
- `frontend/package.json`
- `frontend/tests/charting.test.ts`
- `src/pocket_alpha/desktop/app.py`
- `src/pocket_alpha/desktop/market_view.py`
- `src/pocket_alpha/intelligence/structure/models.py`
- `src/pocket_alpha/intelligence/structure/service.py`
- `src/pocket_alpha/intelligence/technical/indicators.py`
- `src/pocket_alpha/market_data/observation_api.py`
- `src/pocket_alpha/portable/charting.py`
- `src/pocket_alpha/portable/market_observations.py`
- `src/pocket_alpha/portable/structure_kernel.py`
- `src/pocket_alpha/portable/technical_kernel.py`
- `tests/fixtures/chart-kernel-golden-v1.json`
- `tests/test_advanced_charting.py`
- `tests/test_chart_kernel_golden.py`
