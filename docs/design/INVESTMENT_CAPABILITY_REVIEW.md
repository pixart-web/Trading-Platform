# PocketAlpha investment-platform review — 2026-12-04

This review separates implemented financial mechanisms from usable host features, provider
coverage and independently verified acceptance. A professional UI does not establish financial
readiness. Full investment-product acceptance is **NO**; Preview0.3 is a bounded testable phase.

## Competitive reference and priority

| Capability / value to an investor | PocketAlpha status after this phase | Required next work |
|---|---|---|
| Consistent investment navigation and visual identity | New original vector PA/alpha logo, restrained navy/teal/light system on web, tablet and desktop; branded application icons | Broader accessibility, physical-device and sustained-use acceptance |
| Overview / portfolio / market research | New investment overview, existing exact manual web accounting and asset analysis; native explicit per-experiment PAPER portfolio | Consolidated multi-asset native portfolio, account classification and complete data coverage |
| Institutional follows and disclosed holdings | New shared Python SEC13F research module, local follows, bounded complete-report import/retrieval, exact USD values/weights/top10, provenance/history and quantity comparison | Automated authorized update notifications, large-filings streaming, broader disclosures and licensed global fund feeds |
| Trustworthy market coverage | Actual public Coinbase EUR H1 on native; existing normalized historical domain and SEC CompanyFacts in backend | Licensed equities/ETF/FX/fund NAV, trading sessions, splits/dividends, symbol identity mapping and provider SLA |
| Portfolio performance | Exact recorded cash/fees/cost basis/P&L mechanisms; missing marks stay unavailable | Cash-flow-aware TWR/MWR, benchmark/FX conventions, corporate actions and independent reference qualification |
| Fund / ETF look-through | 13F is manager-level disclosure; no fund look-through is claimed | Share-class/ISIN identifiers, dated fund holdings, coverage, duplicate exposure handling and licensing |
| Risk and allocation | Existing independent PAPER limits and research risk intelligence | Consolidated concentrations, factor/sector/country/FX exposure, stress scenarios, missing-data policy and realistic liquidity |
| Screeners and watchlists | Existing stored-report scanner/watchlists in web; new institutional follow list | Native multi-asset coverage, complete scheduled alert delivery and saved research layouts |
| Tax / distributions / planning | Not implemented | Qualified tax-lot accounting by jurisdiction, dividends/distributions, goals and cash-flow planning |
| Backtesting and PAPER | Original shared causal simulation, costs, independent risk and explicit native sessions preserved | Broader strategy/economic qualification, actual forward-performance samples and device endurance |
| Brokerage / live investment | Real order dispatch remains disabled and unqualified | Separately authorized private read-only qualification and later broker/risk/live acceptance; no direct jump |
| Device sync / operational resilience | Local encrypted financial journals/backups; separate local institutional store | Versioned institutional export, protected synchronization, conflict and rollback recovery; desktop/Android backup formats still differ |

## Product decisions

Prioritize a coherent investment workspace and trusted data before adding more metrics or
AI-generated recommendations. Money must remain exact and classified by currency/account origin.
A manager's 13F value is not AUM or a fund NAV. Quantity changes are not trades; price changes,
corporate actions, disclosure omissions, amendments and manager aggregation prevent that inference.
Shorts/cash/global exposures are incomplete. Do not copy historical disclosed positions into orders.

The first bounded phase delivers identity/UI plus source-preserving institutional research. It
does not enable the next roadmap broker phase or claim parity with commercial data terminals.
A practical next phase is consolidated native portfolio/data coverage and physical/endurance
qualification, followed by cash-flow performance and fund look-through. It is not started here.

## Primary-source research

Accessed 2026-12-04. These sources informed priorities; no product screenshots or proprietary
layouts/data were copied.

- Koyfin: https://www.koyfin.com/features/ and https://www.koyfin.com/features/portfolio-tools/
  — custom dashboards, watchlists/screening and portfolio analysis are useful reference areas.
- Morningstar: https://www.morningstar.com/help-center/portfolio/xray
  — fund look-through and overlapping exposures explain why a list of positions is insufficient.
- Interactive Brokers: https://www.interactivebrokers.com/en/portfolioanalyst/overview.php
  — consolidated account/performance reporting is an important portfolio-management goal.
- SEC: https://www.sec.gov/rules-regulations/staff-guidance/frequently-asked-questions-about-form-13f
  — delayed quarterly scope, amendments, omissions and January3 2023 dollar-unit change.
- SEC: https://www.sec.gov/about/developer-resources
  — declared operator/contact User-Agent, fair-access limits and bounded explicit reads.

## Practical test contract

Create a new virtual experiment, inspect actual source/check times, start/pause/resume and restore
its password-encrypted financial backup. Follow a manager, open its official source, retrieve with
an operator contact or import cover+information-table XML with the correct accession/filed date.
Inspect reporting period/receipt/origin, exact quantities and USD weights, then reopen the follow
list. Add another period to inspect descriptive quantity changes. Errors must preserve old reports.
No ready/current/complete state may be inferred when these checks or source coverage are absent.
