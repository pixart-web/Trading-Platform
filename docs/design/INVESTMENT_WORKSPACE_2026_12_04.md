# Investment workspace — assessment and authorized design

Baseline: 58bb47b. Clean tracked tree inspected before edits. This is the first requested
investment-experience phase, not Phase31 broker enablement or a claim that the full vision is
complete. Existing financial authority, risk gates, immutable PAPER journals and backups remain.

## Assessment and gaps

Web already exposes stored analysis, watchlists/scans, manual portfolio accounting/intelligence,
research/PAPER read models and operator gates. Native Android/macOS offer narrower single-market
EUR PAPER experiments and public H1 observations. Screens vary in brand/navigation/readability;
web is a dense long market page, Android repeats diagnostics, desktop is a tabbed research shell.
Institutional follows/holdings are absent. Licensed multi-asset real-time data, consolidated native
multi-asset portfolios, dividends/tax/FX and full economic/endurance validation remain debt.

## Design and change scope before production edits

Identity: custom vector PA/alpha monogram, navy #142B40, teal #087F75, neutral #F3F6F8 and white
surfaces. Positive/negative colours are semantic, not decorative. High contrast, tabular figures,
compact tables, visible timestamps/source/currency and empty/error/loading states. Distinct
investment, markets, institutional research and PAPER execution spaces. Responsive web/tablet,
shared visual identity on native Android and desktop. Preserve working routes/controls.

Add a shared standard-library Python institutional research module, available unchanged through
Chaquopy, desktop and thin internal API. Follow explicit CIK managers locally; retrieve bounded
SEC submissions/13F-HR XML only with an operator-declared contact User-Agent, or import official
cover/information-table XML manually. Fail on provider errors, identity/period mismatch, unsupported
amendments, malformed XML/DTD and overflow. No scraped/fabricated fallback. Immutable snapshots
retain raw-document hashes, period, filed date, actual receipt, accession and source. Values in
USD use Decimal and correct pre/post January3 2023 reported units. Compare disclosed quantities,
not inferred trades/returns. 13F represents a manager's disclosed eligible securities, not each
individual fund, total AUM, current portfolio, transaction timing or complete short/global exposure.

Persistence: separate bounded local SQLite research store, additive creation only. Financial Room,
PAPER SQLite and backend SQL schemas unchanged. Follow lists are local and not synced; portable
PAPER backups do not include institutional research. Explicit read-only SEC access; no broker path.
Web's authenticated proxy validates paths/body bounds and same-origin mutation headers. No secrets
or contact address are bundled/logged. Possible SEC403/rate limits show unavailable; manual import
remains available. No live execution, order approval or forecast model change.

## Acceptance

Follow/unfollow survives reload. Actual or imported SEC report binds matching manager/period/source;
weights and concentration use exact disclosed values, report-date provenance and separate history.
Malformed/partial/additive amendments never masquerade as complete portfolios. No data renders an
honest empty state. All three hosts expose usable branded navigation and preserved PAPER controls.
Ruff/format/mypy/pytest, focused institutional boundary tests, frontend lint/types/tests/build and
browser flows, native build/lint/device paths and desktop package smoke appropriate to changes.
Report exact results/unexecuted checks, all files/migrations, security and financial limitations.

## Primary-source market research (accessed 2026-12-04)

- https://www.koyfin.com/features/ — custom dashboards, watchlists, screening and portfolio analytics.
- https://www.morningstar.com/help-center/portfolio/xray — look-through allocation and overlap.
- https://www.interactivebrokers.com/en/portfolioanalyst/overview.php — consolidated reporting.
- https://www.sec.gov/rules-regulations/staff-guidance/frequently-asked-questions-about-form-13f
  — quarterly scope/delay, reporting units, amendments and incomplete coverage.
- https://www.sec.gov/about/developer-resources — declared User-Agent and fair-access bounds.

These are product-reference priorities, not representations that licensed data or every competing
feature is delivered. Next phase is documented at completion and is not started implicitly.


## Container integration found during validation

The API root filesystem is read-only in deployment. Add a dedicated institutional_data volume
at /app/.private/institutions, owned by existing UID10001; financial PostgreSQL volumes remain
unchanged. Production API joins a provider egress network for explicit public SEC reads; no
inbound ports are added and database/Redis remain isolated. Copy public brand assets into the
Next standalone image. Rollback retains this additive research volume; do not delete it during
an update. Image replacement needs the existing ordinary restart, no financial migration/downtime
operation is run by this task. Container build/start/persistence checks belong to CI.
