# Advanced Charting AC-1 — assessment before implementation

Baseline fc49bec, clean tracked tree. User authorizes incremental block2 Advanced Charting only.
Existing candles/volume, five public native frames, eight stored-history frames, crosshair/pan/zoom,
SMA/EMA local views, technical kernels (SMA/EMA/RSI/MACD/ATR/Bollinger/volume/ROC), structural
HH/HL/LH/LL/BOS/CHOCH, zones and MTF services are preserved. Missing: consistent operational visual
consumption, trend guides/pattern catalogue, oscillator panes, MTF panel and recorded annotation views.

AC-1 shares existing numerical and structural kernels through stdlib portable modules; backend
Pydantic/replay/quality/provenance services remain their existing validation boundary. Record a
pre-extraction synthetic golden digest and require exact output compatibility. No second technical
engine in JS/Kotlin/Tk. New chart facade validates identity/OHLC/ordering/UTC/receipt/gaps and hashes
inputs. Decimal50 half-even, warm-up/undefined nulls, versioned defaults. No inferred missing bars.

History overlays are explicit retrospective reconstructions from data available at actual receipt,
not proof they were known at bar time. Structure markers use confirmation bars. Trend guides connect
confirmed swing evidence; support/resistance are explicitly confirmed levels, not calibrated zones.
Five deterministic candlestick patterns initially (doji/engulfing/inside/hammer), not a universal
pattern recognizer or prediction. MTF uses independently fetched native H1/D1 at one assessment cutoff,
with per-frame missing/stale states and disagreement, no artificial resampling or horizon inference.

Recorded forecast artifact overlays verify immutable identity, market/source/time and hash; they
never create forecasts from downloaded history. Native/macOS can read existing selected PAPER journal;
manual artifact imports are labelled and not authenticated vendor records. Manual entry/exit/SL/TP
are drawing plans, never fills or risk approvals. Real recorded PAPER fills remain distinct when
available. Missing forecast/fill evidence is unavailable, never populated to decorate a chart.

Planned edits: shared technical/structure kernels and existing adapters/models; portable chart facade;
read-only observation action/API/schema; web price chart/control panel; Android chart/bridge/host;
Tk chart/controls; test golden/causal/financial/UI/native/package checks; version/build/CI/report.
No database, journal, encryption, key, credential or order mutation. Main risk is numerical contract
or visual-causality regression: golden digests, existing suites and prefix/future tests are mandatory.
No model profitability or real trading is enabled. Run ruff/format/mypy/pytest and applicable frontend,
Android, desktop and CI qualification. Full report files/migrations/coverage/limits; next block not started.
