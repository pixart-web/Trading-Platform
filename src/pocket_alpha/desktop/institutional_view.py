"""Native desktop view over the same bounded institutional Python research bridge."""

import json
import tkinter as tk
import webbrowser
from collections.abc import Callable
from functools import partial
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Any

from pocket_alpha.portable.institutional_feed import dispatch
from pocket_alpha.portable.institutions import CATALOG


class InstitutionalView:
    def __init__(
        self, parent: ttk.Frame, location: Path, action: Callable[[Callable[[], Any]], None]
    ):
        self.path = location / "institutional-research-v1.sqlite"
        self.action = action
        self.data: dict[str, Any] | None = None
        self.rendered: dict[str, Any] | None = None
        self.cik = tk.StringVar(value="1067983")
        self.name = tk.StringVar(value="Berkshire Hathaway")
        self.agent = tk.StringVar()
        self.accession = tk.StringVar()
        self.filed = tk.StringVar()
        self.cover = tk.StringVar()
        self.holdings = tk.StringVar()
        panes = ttk.Panedwindow(parent, orient="horizontal")
        panes.pack(fill="both", expand=True)
        rail = ttk.Frame(panes, padding=16)
        detail = ttk.Frame(panes, padding=16)
        panes.add(rail, weight=1)
        panes.add(detail, weight=4)
        ttk.Label(rail, text="INVESTMENT MANAGERS", font=("Helvetica", 10, "bold")).pack(
            anchor="w", pady=8
        )
        for manager in CATALOG:
            ttk.Button(
                rail,
                text=manager["name"],
                command=partial(self.choose, manager["cik"], manager["name"]),
            ).pack(fill="x", pady=4)
        ttk.Label(rail, text="YOUR FOLLOWING", font=("Helvetica", 10, "bold")).pack(
            anchor="w", pady=(24, 8)
        )
        self.followed = ttk.Combobox(rail, state="readonly", width=24)
        self.followed.pack(fill="x")
        self.followed.bind("<<ComboboxSelected>>", self.select_followed)
        for title, var in [("Manager CIK", self.cik), ("Display name", self.name)]:
            ttk.Label(rail, text=title).pack(anchor="w", pady=(16, 5))
            ttk.Entry(rail, textvariable=var).pack(fill="x")
        ttk.Button(rail, text="Open manager", command=self.open).pack(fill="x", pady=12)
        ttk.Button(rail, text="Follow manager", command=lambda: self.run("follow")).pack(
            fill="x", pady=4
        )
        ttk.Button(rail, text="Unfollow", command=lambda: self.run("unfollow")).pack(
            fill="x", pady=4
        )
        ttk.Button(rail, text="Official SEC filings ↗", command=self.source).pack(fill="x", pady=12)
        self.summary = tk.StringVar(value="No disclosure imported. Open a manager to begin.")
        ttk.Label(detail, text="Institutional investors", font=("Helvetica", 23, "bold")).pack(
            anchor="w"
        )
        ttk.Label(detail, textvariable=self.summary, wraplength=900, justify="left").pack(
            fill="x", pady=16
        )
        columns = ("issuer", "cusip", "quantity", "value", "weight")
        table_frame = ttk.Frame(detail)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
        for key, title, width in [
            ("issuer", "Issuer / security", 260),
            ("cusip", "CUSIP", 100),
            ("quantity", "Reported quantity", 130),
            ("value", "Reported USD value", 155),
            ("weight", "Weight %", 90),
        ]:
            self.table.heading(key, text=title)
            self.table.column(
                key, width=width, minwidth=70, anchor="w" if key in {"issuer", "cusip"} else "e"
            )
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        pages = ttk.Frame(detail)
        pages.pack(fill="x", pady=8)
        ttk.Button(pages, text="Previous", command=lambda: self.page(-100)).pack(side="left")
        ttk.Button(pages, text="Next 100", command=lambda: self.page(100)).pack(side="left", padx=8)
        ttk.Label(
            detail,
            text="Historical quarterly disclosure, not current holdings or total AUM. "
            "No inferred buys/sells, returns or copy trading. "
            "Many short/cash/global exposures are absent.",
            wraplength=900,
        ).pack(fill="x", pady=12)
        settings = ttk.Notebook(detail)
        settings.pack(fill="x")
        remote = ttk.Frame(settings, padding=10)
        manual = ttk.Frame(settings, padding=10)
        settings.add(remote, text="Retrieve from SEC")
        settings.add(manual, text="Import official XML")
        changes = ttk.Frame(settings, padding=10)
        settings.add(changes, text="Reported quantity changes")
        self.changes = tk.Text(
            changes, height=7, wrap="word", font=("Helvetica", 11), bg="#ffffff", fg="#172f43"
        )
        self.changes.pack(fill="both", expand=True)
        ttk.Label(
            remote, text="Operator/contact User-Agent (sent to SEC only for this request)"
        ).pack(anchor="w")
        ttk.Entry(remote, textvariable=self.agent, width=65).pack(fill="x", pady=7)
        ttk.Button(
            remote, text="Retrieve latest complete 13F", command=lambda: self.run("refresh")
        ).pack(anchor="w")
        for label, var in [
            ("Accession (0000000000-26-000000)", self.accession),
            ("Filed date (YYYY-MM-DD)", self.filed),
        ]:
            line = ttk.Frame(manual)
            line.pack(fill="x", pady=4)
            ttk.Label(line, text=label, width=34).pack(side="left")
            ttk.Entry(line, textvariable=var).pack(side="left", fill="x", expand=True)
        for label, var in [
            ("Choose cover XML", self.cover),
            ("Choose holdings XML", self.holdings),
        ]:
            ttk.Button(
                manual,
                text=label,
                command=partial(self.pick_file, var),
            ).pack(side="left", padx=4, pady=8)
        ttk.Button(manual, text="Validate and import", command=lambda: self.run("import")).pack(
            side="left", padx=8
        )

    def pick_file(self, variable: tk.StringVar) -> None:
        variable.set(filedialog.askopenfilename(filetypes=[("SEC XML", "*.xml")]))

    def choose(self, cik: str, name: str) -> None:
        self.cik.set(cik)
        self.name.set(name)
        self.open()

    def open(self) -> None:
        self.run("state")

    def select_followed(self, event: Any = None) -> None:
        if self.data and self.followed.current() >= 0:
            manager = self.data["follows"][self.followed.current()]
            self.choose(manager["cik"], manager["name"])

    def source(self) -> None:
        from pocket_alpha.portable.institutions import cik_id

        webbrowser.open("https://www.sec.gov/edgar/browse/?CIK=" + cik_id(self.cik.get()))

    def page(self, delta: int) -> None:
        if not self.data or not self.data.get("latest"):
            return
        offset = self.data["offset"] + delta
        if 0 <= offset < self.data["latest"]["row_count"]:
            self.run("state", offset)

    def run(self, action: str, offset: int = 0) -> None:
        request = dict(
            action=action,
            cik=self.cik.get(),
            name=self.name.get(),
            user_agent=self.agent.get(),
            accession=self.accession.get(),
            filed_date=self.filed.get(),
            offset=offset,
        )
        cover, table = self.cover.get(), self.holdings.get()

        def work() -> None:
            if action == "import":
                for field, path, limit in [
                    ("cover_xml", cover, 200000),
                    ("holdings_xml", table, 4000000),
                ]:
                    p = Path(path)
                    if not p.is_file() or p.stat().st_size > limit:
                        raise ValueError(
                            "Select bounded official SEC cover and information-table XML"
                        )
                    request[field] = p.read_text(encoding="utf-8-sig")
            self.data = json.loads(dispatch(str(self.path), json.dumps(request)))

        self.action(work)

    def render(self) -> None:
        if self.data is None or self.data is self.rendered:
            return
        self.rendered = self.data
        self.followed["values"] = [m["name"] for m in self.data["follows"]]
        for child in self.table.get_children():
            self.table.delete(child)
        comparison = self.data.get("comparison")
        self.changes.configure(state="normal")
        self.changes.delete("1.0", "end")
        if comparison:
            self.changes.insert(
                "end",
                f"{comparison['period_from']} → {comparison['period_to']}\n"
                f"{comparison['limitation']}\n\n",
            )
            for change in comparison["changes"]:
                self.changes.insert(
                    "end",
                    f"{change['issuer']} · {change['cusip']} · {change['status']}\n"
                    f"{change['before']} → {change['after']} {change['quantity_type']}\n\n",
                )
        else:
            self.changes.insert(
                "end",
                "Import two different reporting periods for the same manager "
                "to compare disclosed quantities.",
            )
        self.changes.configure(state="disabled")
        report = self.data.get("latest")
        if not report:
            self.summary.set(
                "No report imported for this manager. Follow now, then retrieve "
                "or import a complete official 13F."
            )
            return
        self.summary.set(
            f"{report['manager']} · period {report['period_end']} · filed {report['filed_date']}\n"
            f"Reported USD {report['reported_value_usd']} · {report['row_count']} positions · "
            f"top10 {report['top10_pct']}%\n{report['origin']} · received {report['received_at']}\n"
            f"{len(self.data['reports'])} immutable snapshots. Manual import is not verified."
        )
        for row in report["rows"]:
            self.table.insert(
                "",
                "end",
                values=(
                    row["issuer"] + " / " + row["security_class"] + " " + row["put_call"],
                    row["cusip"],
                    row["quantity"] + " " + row["quantity_type"],
                    row["value_usd"],
                    row["weight_pct"],
                ),
            )
