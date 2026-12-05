"""Explicit, bounded SEC public reads. No startup polling, credentials or arbitrary URLs."""

import json
import re
import threading
import time
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from pocket_alpha.portable.institutions import (
    InstitutionalStore,
    cik_id,
    compare_disclosures,
    disclosure,
)

_LOCK = threading.Lock()
_LAST = 0.0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


class SecDisclosures:
    def __init__(self, user_agent: str):
        if (
            not 8 <= len(user_agent) <= 200
            or "@" not in user_agent
            or any(ord(c) < 32 or ord(c) > 126 for c in user_agent)
        ):
            raise ValueError("SEC requires a declared operator/contact User-Agent")
        self.user_agent = user_agent

    def get(self, url: str) -> bytes:
        global _LAST
        if not re.fullmatch(
            r"https://(?:data\.sec\.gov/submissions/CIK[0-9]{10}\.json|www\.sec\.gov/Archives/edgar/data/[0-9]+/[0-9]{18}/[A-Za-z0-9_.-]+)",
            url,
        ):
            raise ValueError("Unapproved SEC resource")
        with _LOCK:
            time.sleep(max(0, 0.5 - (time.monotonic() - _LAST)))
            _LAST = time.monotonic()
        try:
            with build_opener(NoRedirect).open(
                Request(
                    url,
                    headers={
                        "User-Agent": self.user_agent,
                        "Accept": "application/json, application/xml",
                    },
                ),
                timeout=12,
            ) as response:
                body = bytes(response.read(4_000_001))
                if len(body) > 4_000_000:
                    raise ValueError("SEC document exceeds byte budget")
                return body
        except (HTTPError, URLError, OSError, TimeoutError) as error:
            raise ValueError(
                "SEC unavailable or access denied; existing reports are preserved. "
                "Import official XML or retry later."
            ) from error

    def latest(self, cik: str) -> dict[str, Any]:
        cik = cik_id(cik)
        submission = json.loads(
            self.get(f"https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json")
        )
        if cik_id(str(submission["cik"])) != cik:
            raise ValueError("SEC submission CIK mismatch")
        recent = submission["filings"]["recent"]
        forms = recent["form"]
        if len(forms) > 10000:
            raise ValueError("Submission index budget exceeded")
        index = next((i for i, f in enumerate(forms) if f in {"13F-HR", "13F-HR/A"}), None)
        if index is None:
            raise ValueError("No recent 13F-HR; older submission pagination is not supported")
        accession = recent["accessionNumber"][index]
        if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
            raise ValueError("Invalid SEC index accession")
        base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/"
        entries = json.loads(self.get(base + "index.json"))["directory"]["item"]
        candidates = [
            e["name"] for e in entries if re.fullmatch(r"[A-Za-z0-9_.-]+\.xml", e.get("name", ""))
        ]
        if len(candidates) > 8:
            raise ValueError("Too many XML files; manual verified import required")
        primary = recent["primaryDocument"][index]
        if primary not in candidates:
            # Some SEC indexes name an XSL rendering; admit only its base XML from the index.
            primary = primary.rsplit("/", 1)[-1]
        if primary not in candidates:
            raise ValueError("Primary cover XML missing from index")
        cover = self.get(base + primary).decode("utf-8-sig")
        table: str | None = None
        for name in candidates:
            if name == primary:
                continue
            body = self.get(base + name).decode("utf-8-sig")
            if "infoTable" in body and "informationTable" in body:
                if table is not None:
                    raise ValueError("Ambiguous multiple information tables")
                table = body
        if table is None:
            raise ValueError("Complete information table not found")
        return disclosure(
            cik,
            accession,
            recent["filingDate"][index],
            cover,
            table,
            datetime.now(UTC).isoformat(),
            origin="SEC_EDGAR",
        )


def dispatch(path: str, request_json: str) -> str:
    """Host bridge: only explicit research actions, fixed storage path supplied by host."""
    if len(request_json.encode()) > 6_000_000:
        raise ValueError("Research request budget exceeded")
    request = json.loads(request_json)
    store = InstitutionalStore(path)
    action = request.get("action", "state")
    cik = request.get("cik")
    if action in {"follow", "unfollow"}:
        store.follow(cik, request["name"], action == "follow")
    elif action == "refresh":
        store.save(SecDisclosures(request["user_agent"]).latest(cik))
    elif action == "import":
        store.save(
            disclosure(
                cik,
                request["accession"],
                request["filed_date"],
                request["cover_xml"],
                request["holdings_xml"],
                datetime.now(UTC).isoformat(),
            )
        )
    elif action != "state":
        raise ValueError("Unknown research action")
    state = store.state(cik)
    # Full immutable documents remain on disk; UI bridge is bounded and paginates latest rows.
    history = state["history"]
    previous = (
        next((h for h in history[1:] if h["period_end"] < history[0]["period_end"]), None)
        if history
        else None
    )
    state["comparison"] = (
        compare_disclosures(history[0], previous) if previous is not None else None
    )
    state["reports"] = [
        {k: v for k, v in h.items() if k != "rows"} | {"row_count": len(h["rows"])} for h in history
    ]
    offset = int(request.get("offset", 0))
    if not 0 <= offset <= 10000:
        raise ValueError("Invalid row offset")
    state["latest"] = (
        (
            {k: v for k, v in history[0].items() if k != "rows"}
            | {
                "row_count": len(history[0]["rows"]),
                "rows": history[0]["rows"][offset : offset + 100],
            }
        )
        if history
        else None
    )
    del state["history"]
    state["offset"] = offset
    return json.dumps(state, separators=(",", ":"))
