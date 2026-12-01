# Functional audit against the 28-area product brief — 2026-11-30

Baseline inspected: `8144930`. The installed Preview 0.1 is frozen at `f3ad549`; it is not the latest source branch. Neither is the complete investment OS described in the supplied brief. Passing engineering tests cannot be converted into a percentage of product completion or proof of trading profitability.

## Why a 50-unit PAPER experiment did nothing

The published APK has no automatic trading loop or forecast producer and makes no automatic submissions. Its operational controls are manual, EUR-denominated single-market experiments. The later branch's strategy review is read-only and supplies no forecasts. An initial virtual balance is not an instruction to place orders.

Additionally, the immutable old profile uses a 3,600-second pending lifetime with H1 candles. The simulator requires a full bar whose open is strictly after approval. That order lifetime cannot reach such a complete H1 bar. The old kernel also refuses processing across the UTC date boundary. Together these prevent a two-day manual experiment from becoming a functioning unattended programme. These are implementation gaps, not evidence that the amount 50 is intrinsically insufficient or that the market had no opportunity.

The user confirmed that the reported money was fictitious PAPER capital. Live execution remains excluded. Both current standalone hosts support EUR spot experiments; no USD/EUR conversion is inferred from a dollar sign.

## Comparison with requested scope

| Area | Existing Python/server capability | Android / macOS gaps and current integration scope |
|---|---|---|
| 1 Market Intelligence | Normalized market/domain types; bounded Coinbase ingestion; public SEC/context adapters | Android actual EUR spot H1 history. Desktop public H1 adapter added. Equities/FX/derivatives streams, order books and broad licensed real-time coverage are not integrated. |
| 2 Advanced Charting | Web candles, technical/structure/zone overlays | Native candles and SMA/EMA; desktop actual candle chart. Drawing tools, all indicator panels, forecast/position overlays and full timeframe parity remain missing. |
| 3 Technical Intelligence | Shared technical, structure, zones, multi-timeframe and regimes | Native qualified SMA/EMA and trend decision projections. Full local technical catalogue, divergences and multi-frame UI remain incomplete. |
| 4 Quant Engine | Statistical baseline, temporal research/calibration and evaluation contracts | New shared historical-drift Gaussian research model. No validated ensemble, financial factor suite or continuously learning promoted model. |
| 5 Alpha Engine | Immutable forecast/outcome contracts and research producers | New actual-time forecast production for H1/4H PAPER, explicitly uncalibrated. No validated universal predictor or calibrated cross-market confidence. |
| 6 Pocket/Opportunity Score | Versioned explained research scores and economic filters | Native/local score pipeline and actual-market rankings are not integrated. No illustrative 84/100 score is manufactured. |
| 7 Confidence Matrix | Some forecast/evidence confidence contracts | Five-dimensional model/data/regime/catalyst/consensus matrix is absent. No illustrative percentages are used. |
| 8 Scanner | Stored-report filtering/ranking and watchlists in server domain | Simultaneous native opportunity scanner, scheduled watchlists and alerts remain missing. |
| 9 Fundamentals | Immutable facts and public SEC ingestion/read views | Standalone company comparisons and fundamental integration in forecasts remain missing. |
| 10 Events | Causal news/sentiment/macro observation and report contracts | Continuous real-news/economic-calendar/catalyst pipeline is not delivered. Provider coverage/licensing and point-in-time evaluation are required. |
| 11 Alpha Graph | No complete relationship-graph product | Missing. Portfolio correlations are not an Alpha Graph. |
| 12 AI Analyst | No complete evidence-bound conversational analyst | Missing. No LLM price inventions; secure model/provider configuration and grounded explanations remain required. |
| 13 Portfolio | Manual portfolios and descriptive risk/intelligence | Standalone experiments hold one spot position each. Shared multi-asset capital, sector/factor attribution and consolidated portfolio UX remain incomplete. |
| 14 PAPER | Causal spot LONG simulation with risk, fees, spread, slippage, capacity and partial fills | Experimental loop now being integrated. Native SHORT, leverage, limit orders and realistic intrabar stop/take-profit are not implemented. Stops are observed-close research rules. |
| 15 Autopilot | Fail-closed orchestration architecture and synthetic qualification | Previous APK: absent. New local PAPER session integrates explicit start/pause/stop, actual-data checks, decisions and risk. Full multi-asset/multi-strategy autonomy and physical endurance are not accepted. |
| 16 Strategies | One versioned SMA trend family and lifecycle/allocation | Research SMA/forecast/directional path added to standalone. Momentum/reversion/breakout families and adaptive promoted selection remain missing. |
| 17 Backtesting | Shared causal event-driven research, cost attribution and evaluation | Desktop consumes the same simulator; full standalone backtest/research configuration UI and cross-asset validation remain missing. |
| 18 Risk | Independent cash/exposure/order/loss/drawdown/kill checks | New host orders still pass existing risk. No guaranteed loss caps, complete correlation risk or universal leveraged risk model is claimed. |
| 19 Derivatives | Conditional isolated-linear research and synthetic mechanisms | Standalone derivatives execution is absent. No SHORT/futures/leverage authorisation is added. |
| 20 Prediction Ledger | Immutable forecasts, separate outcomes and reference evaluation | Shared forecast records and separate post-expiry observations added to local research journals. Longitudinal real-data calibration/performance acceptance remains pending. |
| 21 Model Registry | Immutable definitions, controlled research promotion/degradation | Standalone champion/challenger training/evaluation UI and native registry persistence are incomplete. No automatic promotion from this baseline. |
| 22 Exchanges | Public Coinbase; backend private Binance GET-only qualification architecture | No APK/DMG live order submission, withdrawals or transfer credentials. KuCoin/native write integration remains future work. |
| 23 OMS | Risk approvals, partial fills, idempotency, durable replay and synthetic broker mechanisms | Experimental simulated orders only. No claim of live exchange reconciliation or real OMS readiness. |
| 24 Live Control Plane | Persisted operator gates in backend architecture; native dispatch blocked | Real money remains deliberately disabled, as requested by the current testing plan. |
| 25 Research Center | Research experiments and read views | Complete local research workspace, comparative reports and AI Analyst integration remain incomplete. |
| 26 Journal / Analytics | Accounting, trading audit and research metrics | Local journals and basic authoritative P&L/fees. Comprehensive per-strategy/regime comparative analytics are incomplete. |
| 27 Security / Infrastructure | Backend checks, TLS, migrations, audit; Android Keystore and portable backup | Desktop Keychain/AES-GCM added. Biometric app gating, production signing/notarisation, full device endurance and complete release acceptance remain missing. |
| 28 External API | Authenticated/read-only service APIs | Commercial external API is future scope; not a current priority or delivered SaaS product. |

## Implementation design and migration risks

The first repair is a genuine bounded experimental PAPER path, not a renaming of a read-only screen. A standard-library Python intelligence module runs unchanged in Chaquopy on Android and in the local macOS Python bundle. It calculates a versioned historical-drift forecast from actual received prices, using Gaussian/stationary-return assumptions, publishing at actual generation time with raw input evidence/hash. Probabilities remain UNCALIBRATED. Forecasts are not retrospectively reconstructed from newly imported data.

The existing native financial authority remains independent and authoritative on Android; the existing Python strategy, risk and simulated-execution engine remain authoritative on macOS. Their arithmetic is compared using explicit synthetic oracle fixtures. Both are research-only hosts, with no broker write port.

Android adds an encrypted research journal through a non-destructive Room v1→v2 migration. New experiment profiles use a 10,800-second H1 order lifetime and observed-mark UTC daily rollover. Old headers/policies/events retain their exact replay semantics, including their old constraints. Accounts are never silently repriced, reset or promoted. Restores preserve old history. A new experiment is required to adopt the changed policy.

The macOS host stores encrypted account/event payloads in SQLite, uses a native Keychain helper, verifies financial replay on load, and offers independent password-encrypted backups. Desktop and Android backup formats differ; no device sync or format interchange is claimed. No Pocket Alpha server, Docker, Redis, Hetzner, exchange secret or Mac is required by Android.

Sessions are explicit and visible. Gaps, disconnects, suspension and restart cancel pending simulation and require user resume. There are no missed-period or delayed catch-up fills. An app/process or device being powered on does not establish observed uptime. No Android/desktop implementation can honestly promise uninterrupted execution while its process/device is terminated.

## Acceptance and reporting

Required acceptance: actual provider observation → causal forecast → directional/strategy decision → portfolio quantity → independent risk → future simulated fill → immutable journal → restart reconciliation → encrypted backup. Deterministic fixtures separately prove 50-EUR mechanics, cost arithmetic and day rollover; they never represent actual performance. A real feed may correctly produce explained NO_TRADE and no fills.

Full product acceptance is **NO** until the gaps above, physical/continuous operation and data/model validation are completed. The old Preview and all 28 areas are not relabelled complete because two installers exist. Exact build/test/SHA/CI and distribution observations belong in the task completion report; unexecuted tests must remain explicit.
