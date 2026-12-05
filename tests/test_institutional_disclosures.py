"""Synthetic protocol qualification. These are not real institutional holdings."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from pocket_alpha.config import Settings
from pocket_alpha.main import create_app
from pocket_alpha.portable.institutional_feed import SecDisclosures, dispatch
from pocket_alpha.portable.institutions import InstitutionalStore, disclosure

COVER = """<edgarSubmission>
<headerData>
<submissionType>13F-HR</submissionType>
<filerInfo>
<filer>
<credentials>
<cik>123</cik>
</credentials>
</filer>
<periodOfReport>09-30-2026</periodOfReport>
</filerInfo>
</headerData>
<formData>
<coverPage>
<filingManager>
<name>SYNTHETIC QUALIFICATION MANAGER</name>
</filingManager>
<isAmendment>false</isAmendment>
</coverPage>
<summaryPage>
<tableEntryTotal>2</tableEntryTotal>
<tableValueTotal>3000</tableValueTotal>
</summaryPage>
</formData>
</edgarSubmission>"""
TABLE = """<informationTable xmlns="urn:synthetic-sec-fixture">
<infoTable>
<nameOfIssuer>SYNTHETIC COMPANY A</nameOfIssuer>
<titleOfClass>COM</titleOfClass>
<cusip>000000001</cusip>
<value>2000</value>
<shrsOrPrnAmt>
<sshPrnamt>20</sshPrnamt>
<sshPrnamtType>SH</sshPrnamtType>
</shrsOrPrnAmt>
</infoTable>
<infoTable>
<nameOfIssuer>SYNTHETIC COMPANY B</nameOfIssuer>
<titleOfClass>COM</titleOfClass>
<cusip>000000002</cusip>
<value>1000</value>
<shrsOrPrnAmt>
<sshPrnamt>10</sshPrnamt>
<sshPrnamtType>SH</sshPrnamtType>
</shrsOrPrnAmt>
</infoTable>
</informationTable>"""


def sample(**kwargs: Any) -> dict[str, Any]:
    return disclosure(
        **(
            dict(
                cik="123",
                accession="0000000123-26-000001",
                filed="2026-11-15",
                cover_xml=COVER,
                holdings_xml=TABLE,
                received_at="2026-12-04T10:00:00Z",
            )
            | kwargs
        )
    )


def test_disclosed_units_provenance_exact_weights_and_immutable_store(tmp_path: Path) -> None:
    report = sample()
    assert report["reported_value_usd"] == "3000"
    assert report["rows"][0]["weight_pct"] == "66.6667"
    assert report["origin"] == "MANUAL_SEC_IMPORT"
    assert report["period_end"] == "2026-09-30"
    assert "not" in report["limitations"].lower()
    store = InstitutionalStore(tmp_path / "research.sqlite")
    store.follow("000123", "Synthetic fixture")
    store.save(report)
    store.save(report)
    reopened = InstitutionalStore(store.path)
    assert reopened.state("123")["history"] == [report]
    assert reopened.state()["follows"] == [{"cik": "123", "name": "Synthetic fixture"}]
    reopened.follow("123", "Synthetic fixture", False)
    assert reopened.state()["follows"] == []
    assert reopened.state("123")["history"] == [report]
    with reopened.connect() as db:
        db.execute(
            "UPDATE disclosures SET payload=replace(payload,'SYNTHETIC COMPANY A','CORRUPTED')"
        )
    with pytest.raises(ValueError, match="integrity"):
        reopened.state("123")


def test_pre2023_values_are_thousands_not_current_dollars() -> None:
    cover = COVER.replace("2026", "2022")
    report = sample(cover_xml=cover, filed="2022-11-15", received_at="2022-12-04T10:00:00Z")
    assert report["reported_value_usd"] == "3000000"
    assert report["rows"][0]["value_usd"] == "2000000"


@pytest.mark.parametrize(
    "patch,match",
    [
        ({"cik": "124"}, "identity"),
        ({"holdings_xml": TABLE.replace("<value>1000</value>", "<value>999</value>")}, "reconcile"),
        ({"cover_xml": COVER.replace("<tableEntryTotal>2", "<tableEntryTotal>3")}, "incomplete"),
        ({"cover_xml": COVER.replace("13F-HR", "13F-HR/A")}, "amendments"),
        ({"cover_xml": '<!DOCTYPE test [<!ENTITY x "EXPANSION">]>' + COVER}, "DTD"),
        ({"filed": "2027-01-01"}, "chronology"),
        ({"holdings_xml": TABLE.replace("<value>2000</value>", "<value>-2000</value>")}, "numeric"),
    ],
)
def test_incomplete_or_hostile_documents_fail_closed(patch: dict[str, Any], match: str) -> None:
    with pytest.raises(ValueError, match=match):
        sample(**patch)


def test_bridge_follow_import_pagination_and_no_synthetic_fallback(tmp_path: Path) -> None:
    path = str(tmp_path / "research.sqlite")
    state = json.loads(dispatch(path, json.dumps(dict(action="state", cik="123"))))
    assert state["latest"] is None
    imported = json.loads(
        dispatch(
            path,
            json.dumps(
                dict(
                    action="import",
                    cik="123",
                    accession="0000000123-26-000001",
                    filed_date="2026-11-15",
                    cover_xml=COVER,
                    holdings_xml=TABLE,
                )
            ),
        )
    )
    assert imported["latest"]["row_count"] == 2
    assert len(imported["reports"]) == 1
    assert "rows" not in imported["reports"][0]
    with pytest.raises(ValueError, match="operator/contact"):
        dispatch(path, json.dumps(dict(action="refresh", cik="123", user_agent="")))
    assert (
        json.loads(dispatch(path, json.dumps(dict(cik="123"))))["latest"]["reported_value_usd"]
        == "3000"
    )


def test_internal_api_uses_isolated_research_store_without_financial_migration(
    tmp_path: Path,
) -> None:
    app = create_app(Settings(institutional_store_path=tmp_path / "api.sqlite"))
    client = TestClient(app)
    response = client.post(
        "/api/v1/institutions/workspace",
        json={"action": "follow", "cik": "123", "name": "Synthetic fixture"},
    )
    assert response.status_code == 200
    assert response.json()["follows"][0]["cik"] == "123"
    assert response.json()["latest"] is None
    assert (
        client.post(
            "/api/v1/institutions/workspace",
            json={"action": "follow", "cik": "../../", "name": "invalid"},
        ).status_code
        == 422
    )


def test_sec_transport_only_admits_fixed_public_resource_paths() -> None:
    feed = SecDisclosures("Synthetic qualification operator test@example.invalid")
    for url in [
        "https://evil.invalid/foo",
        "https://www.sec.gov/Archives/edgar/data/1/123/../../private",
        "http://data.sec.gov/submissions/CIK0000000123.json",
    ]:
        with pytest.raises(ValueError, match="Unapproved"):
            feed.get(url)


def test_quantity_comparison_is_not_a_trade_and_identical_receipts_are_idempotent(
    tmp_path: Path,
) -> None:
    from pocket_alpha.portable.institutions import compare_disclosures

    prior = sample(
        cover_xml=COVER.replace("09-30-2026", "06-30-2026"),
        filed="2026-08-15",
        accession="0000000123-26-000000",
    )
    current = sample(
        holdings_xml=TABLE.replace("<sshPrnamt>20</sshPrnamt>", "<sshPrnamt>25</sshPrnamt>")
    )
    result = compare_disclosures(current, prior)
    assert result["period_from"] == "2026-06-30"
    assert result["changes"][0]["delta"] == "5"
    assert result["changes"][0]["status"] == "REPORTED_INCREASE"
    assert "not verified buys" in result["limitation"]
    store = InstitutionalStore(tmp_path / "research.sqlite")
    store.save(current)
    store.save(
        sample(
            holdings_xml=TABLE.replace("<sshPrnamt>20</sshPrnamt>", "<sshPrnamt>25</sshPrnamt>"),
            received_at="2026-12-04T11:00:00Z",
        )
    )
    assert len(store.state("123")["history"]) == 1
    assert store.state("123")["history"][0]["received_at"] == "2026-12-04T10:00:00+00:00"
    with pytest.raises(ValueError, match="Conflicting"):
        store.save(sample())


@pytest.mark.parametrize("additive_amendment", [False, True])
def test_sec_index_protocol_and_amendment_gate_with_synthetic_transport(
    additive_amendment: bool,
) -> None:
    class SyntheticSec(SecDisclosures):
        def __init__(self) -> None:
            super().__init__("Synthetic protocol qualification test@example.invalid")
            self.calls: list[str] = []

        def get(self, url: str) -> bytes:
            self.calls.append(url)
            if url.endswith(".json") and "/submissions/" in url:
                return json.dumps(
                    {
                        "cik": "0000000123",
                        "filings": {
                            "recent": {
                                "form": ["10-Q", "13F-HR/A" if additive_amendment else "13F-HR"],
                                "accessionNumber": ["0000000123-26-000000", "0000000123-26-000001"],
                                "filingDate": ["2026-10-01", "2026-11-15"],
                                "primaryDocument": [
                                    "quarter.xml",
                                    "xslForm13F_X02/primary_doc.xml",
                                ],
                            }
                        },
                    }
                ).encode()
            if url.endswith("index.json"):
                return json.dumps(
                    {
                        "directory": {
                            "item": [
                                {"name": "primary_doc.xml"},
                                {"name": "holdings.xml"},
                                {"name": "../forbidden.xml"},
                            ]
                        }
                    }
                ).encode()
            if url.endswith("primary_doc.xml"):
                return (
                    COVER.replace("13F-HR", "13F-HR/A") if additive_amendment else COVER
                ).encode()
            assert url.endswith("holdings.xml")
            return TABLE.encode()

    feed = SyntheticSec()
    if additive_amendment:
        with pytest.raises(ValueError, match="Additive amendments"):
            feed.latest("123")
    else:
        report = feed.latest("123")
        assert report["reported_value_usd"] == "3000"
        assert report["manager"] == "SYNTHETIC QUALIFICATION MANAGER"
        assert report["cover_sha256"] and report["holdings_sha256"]
    assert len(feed.calls) == 4
    assert all(
        url.startswith(("https://data.sec.gov/", "https://www.sec.gov/")) for url in feed.calls
    )
    assert not any("forbidden" in url for url in feed.calls)


def test_legal_other_manager_lists_do_not_make_cover_ambiguous() -> None:
    other = (
        "<otherManagersInfo><otherManager><cik>124</cik><name>Fixture A</name></otherManager>"
        "<otherManager><cik>125</cik><name>Fixture B</name></otherManager></otherManagersInfo>"
    )
    cover = COVER.replace("</formData>", other + "</formData>")
    report = sample(cover_xml=cover)
    assert report["manager"] == "SYNTHETIC QUALIFICATION MANAGER"
    assert report["reported_value_usd"] == "3000"
    # Two filer identities, unlike a legal list of other managers, remain forbidden.
    duplicate = COVER.replace("<cik>123</cik>", "<cik>123</cik><cik>124</cik>")
    with pytest.raises(ValueError, match="ambiguous XML field"):
        sample(cover_xml=duplicate)
