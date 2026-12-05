"""Bounded, source-labelled institutional disclosure research; no execution dependency."""

import hashlib
import json
import re
import sqlite3
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext
from pathlib import Path
from typing import Any
from xml.parsers import expat

VERSION = "institutional-disclosures-1"
CATALOG = (
    {"cik": "1067983", "name": "Berkshire Hathaway", "kind": "Investment manager"},
    {"cik": "1350694", "name": "Bridgewater Associates", "kind": "Investment manager"},
    {"cik": "102909", "name": "The Vanguard Group", "kind": "Investment manager"},
    {"cik": "1364742", "name": "BlackRock", "kind": "Investment manager"},
)
LIMITATIONS = (
    "Quarterly SEC 13F disclosure; filing may arrive 45 days after quarter-end. "
    "Not current holdings, total AUM, individual fund holdings or transaction history. "
    "Shorts, cash, many non-US assets and confidential positions are not fully represented. "
    "Reported quantity changes are not verified buys/sells. No copy trading or return estimate."
)


def cik_id(value: str) -> str:
    if not re.fullmatch(r"[0-9]{1,10}", value) or int(value) == 0:
        raise ValueError("A numeric SEC CIK is required")
    return str(int(value))


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def xml_records(text: str) -> list[dict[str, str]]:
    """Expat with DTD/entities disabled, bounded depth/nodes/text. Namespace-independent leaves."""
    if not text or len(text.encode()) > 4_000_000:
        raise ValueError("XML exceeds the 4 MB document budget")
    parser = expat.ParserCreate(namespace_separator="}")
    stack: list[str] = []
    buffers: list[list[str]] = []
    records: list[dict[str, str]] = []
    current: dict[str, str] = {}
    count = 0

    def reject(*args: object) -> None:
        raise ValueError("DTD and entity declarations are forbidden")

    def start(name: str, attrs: dict[str, str]) -> None:
        nonlocal count, current
        count += 1
        if count > 250000 or len(stack) >= 24:
            raise ValueError("XML structural budget exceeded")
        tag = name.split("}")[-1]
        if tag == "infoTable":
            current = {}
        stack.append(tag)
        buffers.append([])

    def end(name: str) -> None:
        value = "".join(buffers.pop()).strip()
        tag = stack.pop()
        if len(value) > 4096:
            raise ValueError("XML field exceeds text budget")
        if value:
            key = "/".join(stack + [tag])
            if key in current:
                # Legal cover pages repeat other-manager blocks. Preserve occurrences;
                # field() still rejects duplicates of a scalar required by our contract.
                key = f"occurrence{count}::{key}"
            current[key] = value
        if tag == "infoTable":
            records.append(current)
            if len(records) > 10000:
                raise ValueError("Holdings exceed the 10000-row budget")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = lambda data: buffers[-1].append(data) if buffers else None
    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = lambda *args: 0
    try:
        parser.Parse(text, True)
    except expat.ExpatError as error:
        raise ValueError("Malformed SEC XML") from error
    return records or [current]


def field(record: dict[str, str], suffix: str, default: str | None = None) -> str:
    values = [v for k, v in record.items() if k == suffix or k.endswith("/" + suffix)]
    if len(values) != 1:
        if not values and default is not None:
            return default
        raise ValueError("Missing or ambiguous XML field: " + suffix)
    return values[0]


def number(value: str) -> Decimal:
    if not re.fullmatch(r"[0-9]{1,22}(\.[0-9]{1,12})?", value):
        raise ValueError("Invalid disclosed numeric value")
    return Decimal(value)


def disclosure(
    cik: str,
    accession: str,
    filed: str,
    cover_xml: str,
    holdings_xml: str,
    received_at: str,
    *,
    origin: str = "MANUAL_SEC_IMPORT",
) -> dict[str, Any]:
    cik = cik_id(cik)
    if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
        raise ValueError("Invalid SEC accession")
    received = datetime.fromisoformat(received_at.replace("Z", "+00:00"))
    if received.tzinfo is None:
        raise ValueError("UTC receipt time is required")
    filed_date = date.fromisoformat(filed)
    cover = xml_records(cover_xml)[0]
    if cik_id(field(cover, "credentials/cik")) != cik:
        raise ValueError("Cover identity differs from manager CIK")
    form = field(cover, "submissionType")
    if form not in {"13F-HR", "13F-HR/A"}:
        raise ValueError("A complete 13F-HR disclosure is required")
    period_text = field(cover, "periodOfReport")
    try:
        period = date.fromisoformat(period_text)
    except ValueError:
        period = datetime.strptime(period_text, "%m-%d-%Y").date()
    if (period.month, period.day) not in {(3, 31), (6, 30), (9, 30), (12, 31)}:
        raise ValueError("13F report must identify a quarter end")
    if not period <= filed_date <= received.astimezone(UTC).date():
        raise ValueError("Report/filing/receipt chronology invalid")
    if form.endswith("/A") or field(cover, "isAmendment", "false").lower() == "true":
        if field(cover, "amendmentType", "") != "RESTATEMENT":
            raise ValueError("Additive amendments are incomplete; import a complete restatement")
    source = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/"
    if origin not in {"SEC_EDGAR", "MANUAL_SEC_IMPORT"}:
        raise ValueError("Unknown disclosure origin")
    with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
        multiplier = Decimal(1 if filed_date >= date(2023, 1, 3) else 1000)
        rows: list[dict[str, Any]] = []
        for index, record in enumerate(xml_records(holdings_xml)):
            cusip = field(record, "cusip").upper()
            if not re.fullmatch(r"[A-Z0-9*@#]{9}", cusip):
                raise ValueError("Invalid disclosed CUSIP")
            shares = number(field(record, "sshPrnamt"))
            value = number(field(record, "value")) * multiplier
            share_type = field(record, "sshPrnamtType")
            option = field(record, "putCall", "")
            if share_type not in {"SH", "PRN"} or option not in {"", "Put", "Call", "PUT", "CALL"}:
                raise ValueError("Unsupported holding unit or option type")
            rows.append(
                dict(
                    row=index,
                    issuer=field(record, "nameOfIssuer"),
                    security_class=field(record, "titleOfClass"),
                    cusip=cusip,
                    quantity=str(shares),
                    quantity_type=share_type,
                    put_call=option.upper(),
                    value_usd=str(value),
                )
            )
        if len(rows) != int(field(cover, "tableEntryTotal")) or not rows:
            raise ValueError("Information table is incomplete relative to cover")
        total = sum((Decimal(r["value_usd"]) for r in rows), Decimal(0))
        if total != number(field(cover, "tableValueTotal")) * multiplier or total <= 0:
            raise ValueError("Information table value does not reconcile with cover")
        rows.sort(key=lambda r: Decimal(r["value_usd"]), reverse=True)
        for row in rows:
            row["weight_pct"] = str(
                (Decimal(row["value_usd"]) / total * 100).quantize(Decimal("0.0001"))
            )
        snapshot: dict[str, Any] = dict(
            schema=VERSION,
            cik=cik,
            manager=field(cover, "filingManager/name"),
            accession=accession,
            form=form,
            period_end=period.isoformat(),
            filed_date=filed,
            received_at=received.astimezone(UTC).isoformat(),
            origin=origin,
            source_url=source,
            currency="USD",
            reported_value_usd=str(total),
            rows=rows,
            limitations=LIMITATIONS,
            top10_pct=str(
                (
                    sum((Decimal(r["value_usd"]) for r in rows[:10]), Decimal(0)) / total * 100
                ).quantize(Decimal("0.0001"))
            ),
            cover_sha256=hashlib.sha256(cover_xml.encode()).hexdigest(),
            holdings_sha256=hashlib.sha256(holdings_xml.encode()).hexdigest(),
        )
    snapshot["snapshot_id"] = digest(snapshot)
    return snapshot


def compare_disclosures(current: dict[str, Any], prior: dict[str, Any]) -> dict[str, Any]:
    """Quantity observations only; never infer trades from corporate actions/amendments."""
    if current["cik"] != prior["cik"] or prior["period_end"] >= current["period_end"]:
        raise ValueError("Comparison requires the same manager and an earlier report period")
    with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):

        def quantities(report: dict[str, Any]) -> dict[tuple[str, ...], tuple[str, Decimal]]:
            result: dict[tuple[str, ...], tuple[str, Decimal]] = {}
            for row in report["rows"]:
                key = (row["cusip"], row["security_class"], row["quantity_type"], row["put_call"])
                quantity = result.get(key, (row["issuer"], Decimal(0)))[1]
                result[key] = (row["issuer"], quantity + Decimal(row["quantity"]))
            return result

        before, after = quantities(prior), quantities(current)
        changed = []
        for key in sorted(before.keys() | after.keys()):
            old = before.get(key, ("", Decimal(0)))[1]
            new = after.get(key, ("", Decimal(0)))[1]
            if old == new:
                continue
            changed.append(
                dict(
                    cusip=key[0],
                    security_class=key[1],
                    quantity_type=key[2],
                    put_call=key[3],
                    issuer=after[key][0] if key in after else before[key][0],
                    before=str(old),
                    after=str(new),
                    delta=str(new - old),
                    status="NEWLY_REPORTED"
                    if key not in before
                    else "NO_LONGER_REPORTED"
                    if key not in after
                    else "REPORTED_INCREASE"
                    if new > old
                    else "REPORTED_DECREASE",
                )
            )
    return dict(
        period_from=prior["period_end"],
        period_to=current["period_end"],
        total_changes=len(changed),
        changes=changed[:100],
        limitation="Disclosed aggregate quantity changes are not verified buys or sells; "
        "corporate actions and coverage changes may explain them.",
    )


class InstitutionalStore:
    """Local research only. Financial accounts/backup formats and trading are untouched."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS follows(cik TEXT PRIMARY KEY, name TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS disclosures("
                "id TEXT PRIMARY KEY,cik TEXT NOT NULL,period TEXT NOT NULL,"
                "received TEXT NOT NULL,payload TEXT NOT NULL)"
            )
        self.path.chmod(0o600)

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def follow(self, cik: str, name: str, enabled: bool = True) -> None:
        cik = cik_id(cik)
        if not name.strip() or len(name) > 160:
            raise ValueError("Manager name must contain 1–160 characters")
        with self.connect() as db:
            if enabled:
                if (
                    db.execute("SELECT count(*) FROM follows").fetchone()[0] >= 100
                    and not db.execute("SELECT 1 FROM follows WHERE cik=?", (cik,)).fetchone()
                ):
                    raise ValueError("Follow limit reached")
                db.execute(
                    "INSERT INTO follows VALUES (?,?) ON CONFLICT(cik) "
                    "DO UPDATE SET name=excluded.name",
                    (cik, name.strip()),
                )
            else:
                db.execute("DELETE FROM follows WHERE cik=?", (cik,))

    def save(self, snapshot: dict[str, Any]) -> None:
        sid = snapshot["snapshot_id"]
        if sid != digest({k: v for k, v in snapshot.items() if k != "snapshot_id"}):
            raise ValueError("Disclosure fingerprint mismatch")
        payload = canonical(snapshot)
        if len(payload.encode()) > 4_000_000:
            raise ValueError("Snapshot byte budget exceeded")
        with self.connect() as db:
            if db.execute("SELECT 1 FROM disclosures WHERE id=?", (sid,)).fetchone():
                return
            for (record,) in db.execute(
                "SELECT payload FROM disclosures WHERE cik=?", (snapshot["cik"],)
            ):
                existing = json.loads(record)
                if (
                    existing["accession"] == snapshot["accession"]
                    and existing["origin"] == snapshot["origin"]
                ):
                    keys = ("cover_sha256", "holdings_sha256", "filed_date", "period_end")
                    if any(existing[key] != snapshot[key] for key in keys):
                        raise ValueError("Conflicting documents for an existing accession")
                    return
            if (
                db.execute("SELECT count(*) FROM disclosures").fetchone()[0] >= 100
                or db.execute(
                    "SELECT coalesce(sum(length(payload)),0) FROM disclosures"
                ).fetchone()[0]
                + len(payload)
                > 64_000_000
            ):
                raise ValueError("Research archive budget reached; history is preserved")
            db.execute(
                "INSERT INTO disclosures VALUES (?,?,?,?,?)",
                (sid, snapshot["cik"], snapshot["period_end"], snapshot["received_at"], payload),
            )

    def state(self, cik: str | None = None) -> dict[str, Any]:
        if cik is not None:
            cik = cik_id(cik)
        with self.connect() as db:
            follows = [
                dict(cik=c, name=n)
                for c, n in db.execute("SELECT cik,name FROM follows ORDER BY name")
            ]
            history = (
                [
                    json.loads(p)
                    for (p,) in db.execute(
                        "SELECT payload FROM disclosures WHERE cik=? "
                        "ORDER BY period DESC,received DESC LIMIT 100",
                        (cik,),
                    )
                ]
                if cik
                else []
            )
        for snapshot in history:
            if snapshot["snapshot_id"] != digest(
                {k: v for k, v in snapshot.items() if k != "snapshot_id"}
            ):
                raise ValueError("Stored disclosure integrity mismatch")
        return dict(catalog=CATALOG, follows=follows, history=history, limitations=LIMITATIONS)
