# Market Intelligence Preview0.4 — completion and coverage

## Summary / phase

MI-1 is the earliest incomplete user-authorized Market Intelligence experience, plus an explicit
redesign from the supplied references. Baseline cb027c7 was clean. Dark graphite surfaces, restrained
teal/amber/red, compact market strip, actual OHLCV chart, L2 snapshot, 24h pulse, ECB reference rates,
Fed releases and source coverage replace the promotional overview. Native tablet/desktop adopt the
same dark identity and observation service. Existing stored-history/PAPER/portfolio/institutional
routes and financial controls remain. No Phase31 broker work or next catalogue section is started.

## Architecture / migrations

One portable Python service performs bounded public GETs and exact Decimal normalization for all
three hosts. Thin FastAPI/Next authenticated gateway, Chaquopy bridge and native Tk view render its
values. Cache is process-local, at most64 resources, original receipts retained; failures never use
synthetic fallback. Coinbase EUR, Binance market-data-only and KuCoin USDT have explicit identities.
No cross-currency averaging/conversion. Snapshot quantities/notionals describe displayed20 levels,
not full liquidity, order acceptance or fillability. Chart floats are presentation approximations;
original values remain decimal strings. Price precision18 fractional/38 total; source volumes30
fractional/38 total. UTC is explicit; last-trade time and stats/window times are distinct.

This is a research observation read model, not an alternative intelligence/forecast/risk/execution
path. No canonical ingestion, forecast recomputation, PAPER strategy input, money state or order is
changed. Research venue selection does not change the existing Coinbase EUR PAPER feed. No new DB,
financial migration, encryption-key/backup/credential identity or dependency is introduced. Rollback
preserves financial journals, institution SQLite and all existing storage. Desktop bundle identity
and filename remain Pocket Alpha PAPER.app; version0.4/build5. Android versionCode5/0.4-market.

## Requested block1 capability audit

| Requested capability | Actual state after MI-1 |
|---|---|
| Real-time monitoring | New opt-in10s REST quote/book polling; not tick-by-tick WebSocket streaming or global real-time coverage |
| Multi-asset | Existing nine-class normalized domain; new cross-host crypto plus daily FX observation view; other native feeds missing |
| Crypto | New public Coinbase/Binance/KuCoin spot adapters, six explicit pairs per venue; source access qualified locally |
| Stocks | Existing identity/history/SEC fundamentals mechanisms; qualified live equity feed missing |
| ETFs | Existing identity/history; licensed operational quote feed missing |
| Indices | Existing identity/history; licensed operational quote feed missing |
| Forex | New ECB daily EUR reference rates; tradable streaming FX/bid-ask missing |
| Commodities | Domain/context representation only; native numeric/price feed missing |
| Futures / derivatives | Existing exact contracts/context/basis/OI/curve mechanisms; operational vendor feed missing |
| Historical market data | Existing canonical ingestion/replay; new shared five native intervals, latest240 closed public spot bars, gaps retained |
| Prices / volumes / liquidity | New actual spot last/rolling24h/volume/spread/displayed-depth values; no global or guaranteed liquidity claim |
| Order books | New checked snapshot books, bounded full input, top20 output; no continuous reconstruction or sequence-gap recovery |
| Corporate fundamentals | Existing SEC CompanyFacts point-in-time import/context, explicit CIK and operator contact; backend, not complete native equities coverage |
| Macroeconomic data | New ECB FX references and Fed releases; existing causal normalized macro schema; CPI/GDP/rates numeric feeds not connected |
| Financial news | New official Fed source view; existing causal news backend; global/commercial newswire missing |
| Earnings information | Existing SEC reported financial facts; no complete earnings calendar, transcript/news feed or guidance |
| Options data | Existing immutable contract/IV/Greeks/skew context; no native vendor observations, full chain or pricing feed |
| Official documents / SEC | Existing13F follows/import/history and CompanyFacts boundaries; no automatic current/full fund portfolio claim |
| Normalization / aggregation | Existing canonical provider ports plus shared multi-source observation composition; each source/currency/time remains independent |

The full Market Intelligence block is PARTIAL. Mechanism tests do not establish qualified source
coverage for every asset or a complete investment terminal. No future feature catalogue is accepted
implicitly. Next: choose a licensed accessible multi-asset provider and instrument/calendar/entitlement
mapping; separately qualify streaming/capture/reconnect. This next phase is NOT started.

## Validation observed locally

- ruff check ., ruff format --check . passed; mypy . passed298 source files.
- Full pytest:1155 passed,233 skipped,2 deprecation warnings in23.36s. PostgreSQL/Redis integration
  must be recorded separately in final CI. New provider qualification25 synthetic tests, no network.
- Frontend lint/typecheck/build passed,78 unit tests,23 existing browser regressions passed.
- Playwright CLI actual form login passed after prefetch fix. Reject external return target; source
  failure removes available quote state; venue currency selection, coverage view and390px responsive
  no-horizontal-overflow passed. Chart/book/official context inspected with actual public data.
  Expected503 console resource errors came from the isolated preview's unavailable live-control
  backend and intentional source-failure qualification; no new JS exception claimed away.
- Actual public reads: Coinbase/Binance/KuCoin snapshots and H1 histories, ECB daily XML and Fed RSS
  passed. Raw source observations remain local qualification evidence, not bundled fixture data.
- Android Gradle unit/lint/debug/test-APK builds passed. Shared embedded Python three-venue exact
  normalization, local production launch and institution UI passed3/3. Actual tablet-viewport
  Binance selection + book + loaded chart passed after stable LazyGrid item identity fix. Compact
  selection and final-source CI results accompany the release manifest. Physical Redmi unexecuted.
- Local PyInstaller/macOS bundle/DMG build and packaged --smoke passed. Final clean-source CI artifact,
  packaged observations diagnostic, signatures/hashes/download results accompany distribution.

## Defects found and corrected

Real Coinbase L2 may have thousands of entries; validate bounded full input then expose20, with a
regression. KuCoin volume precision is retained, and24h open derives from exact changePrice rather
than rounded changeRate. Stats snapshot time is not presented as last-trade time. Retry-After embargo
is shared by origin; polling cannot immediately retry rate-limited sources. Invalid/crossed/duplicate/
oversized/future/DTD/entity/unapproved resources fail. Source errors remain explicit.

Native network-busy grid insertion could recreate an unkeyed observation panel and reset venue;
stable item identity and stronger real-venue/chart assertion prevent this regression. Header/nav are
more compact. Existing web login accepted credentials but reused unauthenticated prefetch content;
fresh same-origin document navigation fixes it, with network error state and external-return rejection.
Session cookies, authentication, fixed upstream path and live gates are preserved.

## Financial, security and economic limits

No forecasts, probabilities, confidence, profitability, balances, fills or global health metrics are
invented. No economic edge or real-time multi-asset acceptance is inferred. No account/secret/private
API/transfer/order methods are used. HTTPS verifies certificates; redirects/arbitrary URLs are denied;
responses1MB, depth10000, source spacing and timeouts bound reads. Caches are disposable; last valid
receipt is never refreshed merely by rendering. Visible stale thresholds are engineering UI policy,
not risk approval or market-session calendars. Source access/geography/licensing still govern use.

ECB rates are dated information references, not transaction prices; Fed releases are not global news
or earnings/sentiment.13F/CompanyFacts limitations remain. No licensed global assets, corporate actions,
complete earnings/fundamental/derivative feeds, physical/endurance/accessibility or all-platform
production acceptance is asserted. PAPER remains experimental; live execution stays disabled.

## Provider research / recommendation

User has XTB, Binance and KuCoin. XTB officially discontinued API access14 March2025; no old xAPI,
xStation scraping or broker credentials are used. Alternative for broader equities/ETFs/FX and
fundamentals: Twelve Data, subject to chosen plan and exchange entitlements. Futures/options coverage
requires separate qualification. No purchase/paid integration was executed.

Primary sources checked2026-12-05:
- https://www.xtb.com/en/help-center/our-platforms/does-xtb-offer-investment-automation-tools
- https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md
- https://www.kucoin.com/docs-new/rest/spot-trading/market-data/get-24hr-stats
- https://www.kucoin.com/docs-new/rest/spot-trading/market-data/get-part-orderbook
- https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-book
- https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html
- https://www.federalreserve.gov/feeds/feeds.htm
- https://twelvedata.com/docs

## Complete changed-file list

- `.github/workflows/ci.yml`
- `android/app/build.gradle.kts`
- `android/app/src/androidTest/java/pt/pocketalpha/MarketObservationAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/MarketObservationUiAndroidTest.kt`
- `android/app/src/androidTest/java/pt/pocketalpha/PublicWorkspaceAndroidTest.kt`
- `android/app/src/main/java/pt/pocketalpha/feature/Theme.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/LocalWorkspaceScreen.kt`
- `android/app/src/main/java/pt/pocketalpha/workspace/MarketObservationWorkspace.kt`
- `android/app/src/main/res/values/strings.xml`
- `desktop/build_macos.py`
- `docs/design/MARKET_INTELLIGENCE_0_4_DESIGN.md`
- `docs/design/MARKET_INTELLIGENCE_0_4_REPORT.md`
- `docs/tablet/IMPORT_AUDIT.json`
- `frontend/app/api/observations/route.ts`
- `frontend/app/investment.css`
- `frontend/app/login/page.tsx`
- `frontend/app/overview/page.tsx`
- `frontend/components/application-shell.tsx`
- `frontend/components/market-intelligence.tsx`
- `frontend/components/price-chart.tsx`
- `frontend/lib/observations.ts`
- `frontend/package.json`
- `frontend/tests/observations.test.ts`
- `src/pocket_alpha/desktop/app.py`
- `src/pocket_alpha/desktop/institutional_view.py`
- `src/pocket_alpha/desktop/market_view.py`
- `src/pocket_alpha/main.py`
- `src/pocket_alpha/market_data/observation_api.py`
- `src/pocket_alpha/portable/market_observations.py`
- `tests/test_market_observations.py`
