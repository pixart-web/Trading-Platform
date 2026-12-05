# Investment Preview0.3 — qualification, 2026-12-05

## Summary / authorized phase

First authorized investment-experience phase: shared identity, professional readable navigation
and institutional-disclosure research across web, Android and macOS. Baseline58bb47b had clean
tracked source. This does not start Phase31 broker integration or accept the full product vision.
See INVESTMENT_CAPABILITY_REVIEW.md for competitive priorities, delivered scope and remaining debt.

## Architecture / file and migration impact

Original vector PA/alpha logo, PNG/macOS icon and Android vector projections use navy/teal/white.
Web adds an investment overview and institutional workspace with authenticated fixed-upstream
proxy, bounded uploads, CSRF mutation checks, Zod response/manager binding and clear provenance.
Android/macOS call the SAME Python portable.institutions / institutional_feed modules. Every
financial order/ledger/forecast/risk authority remains the existing implementation; no broker
or real order is introduced. Desktop Keychain startup is asynchronous/responsive, still fail-closed.

Institutional research uses a separate SQLite store. It creates only new follows/disclosures
tables; no PostgreSQL/Alembic/financial Room or PAPER journal schema migration. Snapshots are
append-only, reconcile XML summary/value/row counts, bind CIK/accession/period and preserve raw
hashes and actual UTC receipt. Same-origin identical accession refreshes preserve the first
snapshot; conflicting documents are rejected. Research is public-content/private-follow state,
not the encrypted financial journal; PAPER backups and cross-device sync do not include it.

The API container gets a dedicated persistent institutional_data volume under existing UID10001;
root stays read-only and no public ports are added. Explicit public-source API reads need provider
egress. Frontend standalone image now copies public branding assets. Rollback retains the new
volume and all existing financial storage. No deployment or production volume mutation is executed.

## Checks observed locally

- ruff check ., ruff format --check ., mypy .: passed; mypy294 source files.
- Final full pytest including XML manager-list and bundled-TLS regressions:1130 passed,233 skipped,
  2 deprecation warnings in20.88s. Integration cases require PostgreSQL/Redis; CI must report them separately.
- Frontend lint/typecheck and74 unit tests passed. Production build passed. Existing21 browser
  regressions plus2 new institutional flows passed (23 total): follow/import/provenance/reload/
  responsive table and honest source failure. Synthetic browser fixtures are labelled and do
  not enter operational storage. Actual code validation covers malformed XML, DTD/entity denial,
  manager mismatch, incomplete totals, old/new dollar units and descriptive quantity differences.
- Android Gradle unit/lint/debug/test-APK/release-APK/AAB builds passed (18 JVM tests). Actual ARM64
  API36 emulator ran institutional embedded-Python/SQLite import+follow persistence, local UI with
  actual Coinbase data, and existing PAPER service:3 passed. Actual50-EUR PAPER decision at
  2026-12-04T23:25 was NO_TRADE / SHORT_CASE_ONLY. It is not a real-market fill/profit claim.
- macOS PyInstaller build/signature/DMG hdiutil and packaged disposable --smoke passed on arm64
  macOS27.2.1 for the initial UI integration. Final clean-source/CI15 artifact verification and
  distribution observation must accompany delivery; pending steps are not relabelled passed.
- Existing mobile OpenAPI and local financial/strategy/operational golden checks unchanged/passed.
- Bandit passed. Candidate-secret scan and final CI results accompany distribution.
- Docker daemon is unavailable locally: Compose/build/start/recreation persistence qualification
  is added to existing disposable CI; YAML syntax parsed locally. No local container result claimed.

## Final validation discoveries

Next.js16.4.2 stopped the build with seven published moderate advisories. Upgraded Next.js and
its lint configuration to16.5.0 with a regenerated lockfile, preserving existing conventions.
Production dependency audit now reports zero vulnerabilities; lint, types,74 unit tests and
production build passed again. Browser regression results accompany delivery. No security gate was disabled.

The temporary Android SDK lost installation metadata/components between checks. Restored Google
API36 r02 metadata and Build Tools36.0.0 from official distributions; build-tools archive SHA1
199ae0047ee61e842f8ee0c6d3918e44fb9a1f83 matches the official repository metadata. Full platform archive SHA1 2c1a80dd4d9f7d0e6dd336ec603d9b5c55a6f576
also matches Google metadata. After complete restoration, Gradle unit/lint/debug/test-APK passed
again in9s. The final bridge + user-interface follow/unfollow tests passed2/2 on ARM64 API36.
The compact1080x2400 institutional UI also passed after scrolling the tested controls into view;
assertions and timeouts were preserved. The final Python suite passed1130 with233 skips in20.88s. Failed dependency attempts are not
labelled ready. The original source/native build and actual-device checks above remain genuine.

Real cover documents can contain repeated other-manager records. The bounded XML parser now
preserves those records while still rejecting ambiguous required filer fields; regression cases
cover both. Synthetic SEC-index transport cases cover selection and reject additive amendments.

The first CI run (29cf96b,47498569299) passed frontend,security,containers,Android build,macOS,
Android local-engine and backend (1356 passed,1 skipped,87% coverage). Its device job exposed an
offscreen test action on the compact viewport; the corrected scroll-first test passed locally.
Final-source CI and downloadable installer hashes are recorded in the release qualification files.

The frozen macOS host now initializes verified HTTPS from its bundled certifi trust roots, so it
does not depend on the build machine's Homebrew certificate path. Explicit operator trust settings
are preserved; missing/invalid trust roots fail closed. Offline tests verify certificate and hostname
checking. CI runs the packaged diagnostic with external certificate directories absent. The optional
--check-public-feed diagnostic reads actual public Coinbase bars without creating an account/order.

Local rebuilt frozen app --check-public-feed passed with PYTHONPATH/PYTHONHOME/SSL_CERT_FILE unset,
SSL_CERT_DIR pointing to an absent directory and PATH=/usr/bin:/bin:240 actual BTC-EUR H1 bars,
last closed2026-12-05T08:00:00Z, received08:49:46Z, tls_origin=bundled-certifi, real money false.
The packaged --smoke and DMG integrity verification also passed. No TLS verification was disabled.

## Financial / security coverage and assumptions

The existing simulated causal future-bar fills, money arithmetic, fees, risk gates, immutable
forecasts and recovery are preserved and remain covered by regressions/oracle fixtures. No new
profitability/calibrated probability, leverage, allocation or execution capability is asserted.
13F values use exact Decimal USD and the January3 2023 dollar vs prior thousand-dollar rule.
Weights/top10 describe reported positions only; no FX conversion, total AUM, prices, fund NAV or
return is inferred. Quantity comparisons aggregate matching CUSIP/class/unit/option identifiers
across two report periods. Corporate actions/omissions/coverage changes prevent trade inference.

SEC fetch is explicitly operator-invoked, declared-contact User-Agent, HTTPS fixed origins,
redirect rejection, bounded requests/time/documents and process-wide request spacing. No contact
is bundled or logged. SEC denial/overflow/unsupported additive amendments fail without replacing
old data. Manual import validates structure/coherence but is NOT independent source authentication.
No test contacts SEC or a broker. Live SEC transport acceptance with an actual operator contact
remains unexecuted; no preloaded invented institutional portfolios or automatic trading fallback.

Whole-store coherent tampering/rollback by a privileged user is not cryptographically prevented.
Local public research file mode600 complements private app storage; there is no new biometric or
hardware attestation claim. Authentication, native encrypted backups and live gates are preserved.

## Limitations / debt / next phase

Full product acceptance NO. Native portfolio remains independent EUR PAPER experiments, not a
consolidated global investment account. No licensed global equities/ETF/fund NAV, tax-lot accounting,
dividend/corporate-action ledger, TWR/MWR, complete ETF look-through or complete native parity is
implemented. 13F is historical quarterly manager-level eligible securities with disclosure delay;
not each fund or current full exposure. Limits:4MB/XML,10000 rows,100 snapshots/64MB archive;
large managers may exceed them and are explicitly unavailable. UI paginates100 positions and
shows at most100 descriptive changes, with coverage counts. Institutional follows remain local;
no background SEC scheduler, email alerts or cross-device merging. Physical Redmi, Doze/thermal,
long endurance, Intel/macOS and native accessibility acceptance remain unexecuted. Mac bundles
are ad-hoc signed/not notarised and may need Keychain authorization. No Play Store publication.

Next phase (not started): consolidated native investment portfolio + trustworthy multi-asset data
and physical/endurance qualification; then cash-flow performance and licensed fund look-through.

## Complete changed-file list at qualification

- `.dockerignore`
- `.github/workflows/ci.yml`
- `Dockerfile`
- `android/app/build.gradle.kts`
- `android/app/src/androidTest/assets/synthetic-13f-cover.xml`
- `android/app/src/androidTest/assets/synthetic-13f-holdings.xml`
- `android/app/src/androidTest/java/pt/pocketalpha/InstitutionalResearchAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/InstitutionalUiAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/PublicWorkspaceAndroidTest.kt`
- `android/app/src/main/java/pt/pocketalpha/feature/Theme.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/InstitutionalWorkspace.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/LocalWorkspaceScreen.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/PaperSessionService.kt`
- `android/app/src/main/res/drawable/ic_launcher.xml`
- `android/app/src/main/res/drawable/ic_notification.xml`
- `android/app/src/main/res/values/strings.xml`
- `brand/IDENTITY.md`
- `brand/pocketalpha-symbol.png`
- `brand/pocketalpha-symbol.svg`
- `brand/pocketalpha.icns`
- `compose.native.yaml`
- `compose.production.yaml`
- `compose.yaml`
- `desktop/build_macos.py`
- `docs/design/INVESTMENT_0_3_VALIDATION_2026_12_05.md`
- `docs/design/INVESTMENT_CAPABILITY_REVIEW.md`
- `docs/design/INVESTMENT_WORKSPACE_2026_12_04.md`
- `docs/tablet/IMPORT_AUDIT.json`
- `frontend/Dockerfile`
- `frontend/app/api/institutions/route.ts`
- `frontend/app/institutions/page.tsx`
- `frontend/app/investment.css`
- `frontend/app/layout.tsx`
- `frontend/app/login/page.tsx`
- `frontend/app/overview/page.tsx`
- `frontend/components/application-shell.tsx`
- `frontend/components/institutional-workspace.tsx`
- `frontend/components/live-mode-indicator.tsx`
- `frontend/components/pocketalpha-logo.tsx`
- `frontend/components/price-chart.tsx`
- `frontend/e2e/institutions.spec.ts`
- `frontend/package.json`
- `frontend/playwright.config.ts`
- `frontend/pnpm-lock.yaml`
- `frontend/proxy.ts`
- `frontend/public/brand/pocketalpha-symbol.svg`
- `frontend/tests/institutions-route.test.ts`
- `src/pocket_alpha/config.py`
- `src/pocket_alpha/desktop/app.py`
- `src/pocket_alpha/desktop/institutional_view.py`
- `src/pocket_alpha/desktop/tls.py`
- `src/pocket_alpha/institutions/__init__.py`
- `src/pocket_alpha/institutions/api.py`
- `src/pocket_alpha/main.py`
- `src/pocket_alpha/portable/institutional_feed.py`
- `src/pocket_alpha/portable/institutions.py`
- `tests/test_institutional_disclosures.py`
- `tests/test_desktop_tls.py`
- `pyproject.toml`
