# Market Intelligence MI-1 / terminal UI — pre-implementation assessment

Baseline cb027c7, clean tracked tree. User explicitly authorizes a dark, compact professional UI
using six supplied references, and incremental delivery of block1 Market Intelligence. The three
pasted feature catalogues have identical SHA256; the remaining27 catalogue sections are reference
context, not authorization to skip to future phases. No Phase31 broker work is started.

## Assessment and gaps

The universal domain represents all planned asset classes, exact candles/quotes/books and provider
mappings. Historical Coinbase ingestion/replay, SEC CompanyFacts fundamentals, derivative contracts/
observation context, Federal Reserve RSS/context and institutional13F are already implemented and
regression-tested. Schema/backend coverage is not operational native feed coverage. Native hosts
primarily expose Coinbase EUR H1 closes. Streaming is a port, not a running global market feed.
Stocks/ETFs/indices/commodities/futures/options need qualified provider access, instrument identity,
calendars and licensing. No credentials/subscription are currently supplied; ask for provider name
without asking for keys in chat. No commercial data scraping or invented quotes.

## Earliest incomplete authorized phase and design

MI-1: shared public observation workspace, not a new prediction/trading engine. One stdlib Python
portable service serves thin FastAPI, Android Chaquopy and desktop Tk hosts. Explicit bounded GET
reads normalize Coinbase spot ticker/24h stats/L2 snapshots/closed candle history, ECB daily EUR FX
reference rates and Federal Reserve official news. Version/identity/origin/actual UTC receipt and
source event timestamps where supplied remain visible. Exact Decimal arithmetic; UI charts alone
use display approximations. Source errors remain unavailable; old timestamps never rejuvenate data.
REST polling is labelled with its interval, never described as tick-by-tick streaming. A snapshot book
is not a continuous reconstructed book. Displayed depth is a bounded subset, not total liquidity.
No automatic imports into canonical financial/research storage; observations cannot approve orders.

Dark graphite panels, restrained teal/amber/negative red, compact typography and dense data grids
adapt the supplied references. Keep existing URLs, market workbench, financial controls, login,
PAPER journals, backups and institutional workspace. Add an operational coverage view explaining
native feeds vs backend-only mechanisms vs missing provider coverage. No decorative neural-network,
confidence, return or global operational metrics without evidence.

## Planned files, migration and risks

New portable market_observations.py, thin market_data observation API, web gateway/read-model and
terminal component/styles, Android observation workspace, desktop observation view, tests and report.
Existing app shells/themes/chart colours/native routing/version/build manifests and CI test selection
may change only as required. No financial database schema, key identity, backup format or broker
change. In-memory bounded caches are disposable; explicit source reads need Internet and provider
terms. UI rollback preserves all existing persisted data. Runtime/visual/native regression is needed
because broad styling can hide controls or reduce contrast. Local data never becomes a source of
fabricated placeholder metrics. Packaging and source versions must match.

## Acceptance criteria

A complete source response has checked identity, exact values/units, actual receipt and explicit
cadence. Ticker/24h/reference dates are distinguished. Invalid/crossed/oversized/future/malformed
records fail. Partial provider failure does not fabricate the missing panel. Market selection cannot
retain another market's quote/book. Polling is opt-in, non-overlapping, paused offscreen/background;
stale data cannot remain labelled fresh. Rates are reference values, not tradable bid/ask. News keeps
official source links/publication. No secret/key/order or arbitrary URL interface is introduced.
Dark responsive dashboard and existing financial flows pass browser/native checks and visual review.
Run ruff/format/mypy/pytest, focused provider tests, frontend lint/types/tests/build/Playwright,
Android build/instrumentation, macOS package smoke and CI integration. Report exact results,
unexecuted provider/physical tests, financial limits, full files and next phase without starting it.

## Findings during qualification

User identified XTB plus Binance/KuCoin. XTB official help confirms API discontinued14 March2025:
https://www.xtb.com/en/help-center/our-platforms/does-xtb-offer-investment-automation-tools
No XTB credential collection or closed API integration is attempted. Add public Binance market-data-
only and KuCoin spot sources alongside Coinbase, explicitly EUR vs USDT, to the same shared read model.
Twelve Data is a researched alternative for broader data, subject to plan/exchange entitlements:
https://twelvedata.com/docs . No subscription purchase, provider key or live readiness is implied.

Actual public-source qualification found Coinbase L2 may have thousands of levels and KuCoin volumes
may exceed18 fractional digits. Validate the complete bounded book (10000 levels/1MB), then expose20
levels; retain exact source-volume precision up to30 fractional/38 total digits. Price constraints
remain18 fractional/38 total. These are observation read models, not canonical financial writes.

Browser QA reproduced an existing login defect: POST login200 and Secure cookie accepted, but cached
unauthenticated Next prefetch leaves the form on Signing in. Minimal corrective scope: fresh same-
origin document navigation on successful login, validated local return target, explicit network failure
state. Authentication/session/CSRF gates unchanged. Add login page to changed files; test the actual
form and external-return rejection. No database or credential migration.
