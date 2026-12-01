# PAPER 0.2 qualification — 2026-12-01

## Summary / phase

Scope: first incomplete standalone operational PAPER integration authorized by the user,
not Phase 31 live/broker work and not completion of the 28-area product. The frozen APK
had no automatic loop/forecaster and an H1 lifetime unable to reach a future full bar.
New immutable accounts correct that lifetime and UTC rollover; original histories are preserved.
See FUNCTIONAL_AUDIT_2026_11_30.md for every requested area and remaining debt.

## Architecture / migrations

One portable Python forecast module serves embedded Android Chaquopy and the packaged macOS
host. Strategy cannot access a broker. Native financial projections are checked against the
original Python strategy/risk/simulator oracle; macOS uses the original Python PAPER engine.
All orders require independent risk. Financial arithmetic uses private Decimal contexts and
UTC timestamps. Forecasts are immutable and outcomes are distinct later observations.

Android Room migration 1→2 is additive: local_research plus researchRevision/researchHead.
A disposable v1 SQLite fixture proves preservation of encrypted original headers/balances,
research chaining, portable restore and rejection of deleted research tails. Old profile replay
is unchanged; new policy requires a new experiment. No backend/Alembic migration is added.
Desktop uses its own encrypted SQLite schema and separate portable-backup format. No sync.

## Observed local validation

- ruff check ., ruff format --check ., mypy .: passed; mypy 286 source files.
- Final full pytest including Keychain timeout regression: 1111 passed, 233 skipped,
  2 deprecation warnings in 22.35s. Service integration skips require PostgreSQL/Redis
  and run in CI.
- Focused shared-Python/desktop suite after timeout change: 14 passed in 0.49s.
- Android Gradle testDebugUnitTest: 18 tests, 0 failures; lintDebug passed.
- assembleDebug/assembleDebugAndroidTest and assembleRelease/bundleRelease passed. Release
  outputs are unsigned; the distributable test APK is debug-signed.
- ARM64 API36 emulator, isolated emulator-5580: create/portable/migration 3 passed;
  force-stop/recovery 1 passed; device-key-loss rejection 1 passed.
- Actual public Coinbase instrumented tests: foreground PAPER session + provider/portable
  account + local UI 3 passed; final pause-race repair retest service + UI 2 passed.
  Actual 50-EUR disposable account produced persisted NO_TRADE / NO_CASE_PASSED. Real data
  had 240 BTC-EUR H1 bars, latest 2026-12-01T08:00:00Z. This is operation evidence, not profit.
- Embedded Python forecast, native sizing/risk/future fill and UTC rollover match the original
  Python 50-EUR synthetic oracle exactly. Synthetic engineering fixtures are labelled and do
  not enter operational user accounts. No actual-market fill/profit is asserted.
- Android landscape screenshot inspected: real provider, candle chart and SMA/EMA rendered.
- macOS bundle build, deep strict ad-hoc signature, packaged --diagnose and --smoke without
  developer Python, and hdiutil verify passed on arm64/macOS 27.2.1. Packaged Python3.12.16,
  cryptography50.0.0, pydantic2.13.5; real_money_enabled=false.
- Actual-feed desktop source controller previously produced persisted NO_TRADE with 50 EUR;
  bundle Keychain/window validation hit an OS authorization wait. Added a 30-second bounded
  failure with explicit key-preservation guidance; desktop native-interaction/endurance
  acceptance remains incomplete. Automated smoke uses an explicitly disposable key/store.
- pip-audit desktop/requirements.lock: no known vulnerabilities; bandit -r src -ll -q passed.
  Artifact SHA/signature, clean-source bundle and GitHub CI/distribution checks are reported
  with final delivery; pending results are not treated as passed here.

## Financial / economic assumptions

Only virtual EUR spot LONG, one market/position/pending order per experiment. H1 closes are
historical mark proxies, not current bid/ask. Forecast horizon4H is separate from H1 bars.
The baseline uses 60–121 actual observations, stationary normal return assumptions and
uncalibrated probabilities. No empirical confidence, profitability or ruin estimate is implied.
Fees10bp, full spread10bp, slippage5bp, impact5bp, collar5%, volume participation1%, 20%
cash buffer, max position10%, order cap100 EUR, daily loss3%, drawdown10%, pending10800s.
These are explicit experimental parameters, not recommendations or guaranteed loss bounds.
Stops are observed-close rules, not exchange intrabar stops. Outcomes use first available H1
close at/after expiry and remain descriptive, not exact-horizon calibration evidence.

## Security / limits / debt

No exchange write port, credential input, withdrawals, real-money orders or live enablement.
Android uses Keystore/AES-GCM; desktop Keychain/AES-GCM; password-derived portable backups
are bounded to64MiB. Research chains detect partial edits/tail deletion, not coherent whole-store
rollback by a privileged attacker. Biometrics, Developer-ID/notarisation and production signing
remain absent. No private device/app secrets are committed. Forecast raw evidence is retained
with a digest; public Gradle artifact checksums are not credentials.

No uninterrupted 24/7 guarantee: service/process/network gaps suspend, recovered pending
orders cancel, explicit resume is required. No historical catch-up fills. Pause/kill preserve
inventory. Redmi Pad2 physical testing, battery/thermal, sleep/Doze, two-day endurance, Intel
macOS and full accessibility acceptance are unexecuted. 4GB-device memory stress is unverified.
Local macOS Homebrew libraries require27; this DMG declares its tested OS conservatively.
No external SaaS/data licensing coverage or full web/native feature parity is claimed.

Next phase (not started): physical/endurance and forward economic qualification, then
prioritized missing standalone intelligence/scanner/portfolio UX. Full product acceptance NO.

## Complete changed-file list at qualification

- `.github/workflows/ci.yml`
- `android/app/build.gradle.kts`
- `android/app/src/androidTest/assets/operational-paper-golden.json`
- `android/app/src/androidTest/java/pt/pocketalpha/EmbeddedPaperAssertions.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/LocalStandaloneEngineTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/PublicWorkspaceAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/RealPaperSessionAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/ResearchLedgerAndroidTest.kt`
- `android/app/src/main/AndroidManifest.xml`
- `android/app/src/main/java/pt/pocketalpha/local/FinancialKernel.kt`
- `android/app/src/main/java/pt/pocketalpha/local/LocalLedger.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/LocalWorkspaceModel.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/LocalWorkspaceScreen.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/PaperIntelligence.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/PaperSessionService.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/PortableBackup.kt`
- `android/app/src/main/res/values/strings.xml`
- `android/app/src/test/java/pt/pocketalpha/OperationalKernelTest.kt`
- `android/app/src/test/resources/operational-paper-golden.json`
- `android/build.gradle.kts`
- `android/gradle/verification-metadata.xml`
- `desktop/Keychain.swift`
- `desktop/build_macos.py`
- `desktop/launcher.py`
- `desktop/requirements.lock`
- `docs/audit/FUNCTIONAL_AUDIT_2026_11_30.md`
- `docs/desktop/BUILD_AND_INSTALL.md`
- `docs/tablet/AUTOPILOT_RUNTIME.md`
- `docs/tablet/IMPORT_AUDIT.json`
- `docs/tablet/PAPER_0_2_INSTALL.md`
- `docs/tablet/RELEASE_READINESS.md`
- `docs/tablet/TABLET_ARCHITECTURE.md`
- `pyproject.toml`
- `requirements.lock`
- `src/pocket_alpha/desktop/__init__.py`
- `src/pocket_alpha/desktop/app.py`
- `src/pocket_alpha/desktop/config.py`
- `src/pocket_alpha/desktop/engine.py`
- `src/pocket_alpha/desktop/public.py`
- `src/pocket_alpha/desktop/storage.py`
- `src/pocket_alpha/portable/__init__.py`
- `src/pocket_alpha/portable/intelligence.py`
- `tests/operational_paper_vectors.py`
- `tests/test_desktop_paper.py`
- `tests/test_portable_intelligence.py`
- `docs/audit/PAPER_0_2_VALIDATION_2026_12_01.md`
