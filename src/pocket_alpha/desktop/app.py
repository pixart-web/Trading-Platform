"""Local macOS research app. UI renders authoritative PAPER state; no real execution."""

import argparse
import json
import sys
import threading
import tkinter as tk
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import ROUND_HALF_EVEN, Context, localcontext
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any
from uuid import uuid4

from pocket_alpha.desktop.config import configuration
from pocket_alpha.desktop.engine import DesktopPaperEngine
from pocket_alpha.desktop.public import PublicMarkets
from pocket_alpha.desktop.storage import DesktopStore
from pocket_alpha.portable.intelligence import instant


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class Controller:
    def __init__(self, store: DesktopStore) -> None:
        self.store = store
        self.feed = PublicMarkets()
        self.namespace: str | None = None
        self.engine: DesktopPaperEngine | None = None
        self.bars: list[dict[str, Any]] = []
        self.market = "BTC-EUR"
        self.running = False
        self.automatic = False
        self.interrupt = threading.Event()
        self.last_poll: datetime | None = None
        self.message = "Stopped — no automatic session is running"

    def refresh(self) -> None:
        self.bars = self.feed.candles(self.market)
        self.message = "Actual Coinbase H1 observations received; no simulated performance implied"

    def create(self, capital: str) -> None:
        if self.running:
            raise ValueError("Pause the current session first")
        rules = self.feed.products()[self.market]
        self.refresh()
        at = utc_now()
        config = configuration(
            self.market,
            capital,
            rules["step"],
            rules["minimum"],
            instant(str(self.bars[-1]["open_time"])),
        )
        namespace = self.store.create(
            dict(
                account_id=str(uuid4()),
                config=config.model_dump(mode="json"),
                created=at,
                bootstrap=self.bars,
            )
        )
        self.select(namespace)
        self.message = "New virtual experiment created; press Start to run experimental PAPER"

    def select(self, namespace: str) -> None:
        if self.running:
            raise ValueError("Pause before switching experiments")
        self.engine = self.store.load(namespace)
        self.namespace = namespace
        self.market = self.engine.config.market.market_id
        self.message = "Journal reconciled. Previous sessions do not automatically resume."

    def record(self, record: dict[str, Any]) -> None:
        if self.namespace is None:
            raise ValueError("Select an experiment")
        try:
            self.store.append(self.namespace, record)
        except Exception:
            self.running = False
            self.engine = self.store.load(self.namespace)
            raise

    def poll(self) -> None:
        if not self.running or self.engine is None or self.interrupt.is_set():
            return
        if self.last_poll and (datetime.now(UTC) - self.last_poll).total_seconds() > 120:
            self.pause("INTERRUPTED — observation gap; explicit resume required")
            return
        self.refresh()
        if self.interrupt.is_set():
            return
        at = utc_now()
        try:
            record = self.engine.observe(self.bars, at, evaluate_strategy=self.automatic)
            if record is None and any(
                p.expires_at <= instant(at) for p in self.engine.state().pending
            ):
                from pocket_alpha.paper_trading.models import PaperInput

                record = self.engine.process(
                    PaperInput(event_id=uuid4(), at=instant(at), kind="HEARTBEAT"),
                    evaluate_strategy=False,
                )
            if record:
                self.record(record)
            self.last_poll = datetime.now(UTC)
            state = self.engine.state()
            proposal = self.engine.strategy.memory.proposal
            explanation = (
                f"{proposal.action}: {proposal.reason}"
                if proposal and self.automatic
                else f"Manual order: {state.orders[-1].state}"
                if state.orders and not self.automatic
                else (state.reason or "Waiting for evidence")
            )
            self.message = (
                f"{state.status} · last check {at} · waiting for a new H1 bar"
                if record is None
                else (
                    f"{state.status} · {explanation} · "
                    f"orders {len(state.orders)} / fills {len(state.fills)}"
                )
            )
            if not self.automatic and not self.engine.runtime.sim.pending:
                self.running = False
                self.message = "Manual order monitoring completed · " + explanation
            if state.status in {"HALTED", "CLOSED", "SUSPENDED"}:
                self.running = False
        except Exception:
            self.pause("DEPENDENCY_OR_DATA_FAILURE — see error; no catch-up fills")
            raise

    def start(self) -> None:
        if self.running:
            raise ValueError("A session is already running; pause before changing mode")
        if self.engine is None:
            raise ValueError("Create or select a PAPER experiment")
        if self.engine.state().status in {"HALTED", "CLOSED"}:
            raise ValueError("This experiment is terminal; preserve it and create another")
        self.interrupt.clear()
        self.refresh()
        at = utc_now()
        # Every start cancels recovered pending orders before any observation rebase.
        self.record(self.engine.pause(at))
        self.record(self.engine.rebase(self.bars, at))
        self.running = True
        self.automatic = True
        self.last_poll = datetime.now(UTC)
        self.poll()
        if self.engine.state().status == "SUSPENDED":
            self.record(self.engine.reconcile(utc_now()))
            self.running = self.engine.state().status == "ACTIVE"

    def manual(self, side: str, quantity: str) -> None:
        if self.running:
            raise ValueError("Pause the automatic session before placing a manual order")
        if self.engine is None:
            raise ValueError("Create a virtual experiment first")
        if self.engine.runtime.sim.pending:
            raise ValueError("Pause to cancel the existing pending order first")
        self.refresh()
        at = utc_now()
        self.record(self.engine.rebase(self.bars, at))
        from pocket_alpha.desktop.engine import canonical_bar
        from pocket_alpha.paper_trading.models import PaperInput

        self.record(
            self.engine.process(
                PaperInput(
                    event_id=uuid4(),
                    at=instant(at),
                    kind="CANDLE",
                    candle=canonical_bar(self.bars[-1]),
                ),
                evaluate_strategy=False,
            )
        )
        self.record(self.engine.manual(side, quantity, at))
        last = self.engine.state().orders[-1]
        self.interrupt.clear()
        self.running = bool(self.engine.runtime.sim.pending)
        self.automatic = False
        self.last_poll = datetime.now(UTC)
        self.message = f"Manual PAPER {side} · {last.state} · {last.reason}; future bars required"

    def pause(self, reason: str = "OPERATOR_PAUSE") -> None:
        self.running = False
        self.interrupt.set()
        if self.engine:
            self.record(self.engine.pause(utc_now()))
        self.message = reason + " — pending simulation cancelled; inventory preserved"

    def kill(self) -> None:
        self.running = False
        self.interrupt.set()
        if self.engine:
            self.record(self.engine.kill(utc_now()))
        self.message = "KILL SWITCH — experiment permanently halted"


class Application:
    def __init__(self, root: tk.Tk, controller: Controller) -> None:
        self.root = root
        self.c = controller
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        root.title("Pocket Alpha — PAPER 0.2 Experimental")
        root.geometry("1360x900")
        root.minsize(1000, 700)
        root.configure(bg="#061018")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background="#061018")
        style.configure(
            "TLabel", background="#061018", foreground="#dce6ed", font=("Helvetica", 12)
        )
        style.configure("TButton", padding=10, background="#102c3d", foreground="#dce6ed")
        style.configure("TNotebook", background="#061018")
        style.configure(
            "TNotebook.Tab", padding=(20, 12), background="#0e2634", foreground="#dce6ed"
        )
        shell = ttk.Frame(root, padding=20)
        shell.pack(fill="both", expand=True)
        ttk.Label(
            shell,
            text="POCKET ALPHA · local PAPER research",
            font=("Helvetica", 23, "bold"),
            foreground="#17d5ab",
        ).pack(anchor="w")
        ttk.Label(
            shell,
            text=(
                "Virtual capital only · no broker credentials or real order submission · "
                "uncalibrated model"
            ),
        ).pack(anchor="w", pady=(5, 15))
        toolbar = ttk.Frame(shell)
        toolbar.pack(fill="x")
        self.market = tk.StringVar(value="BTC-EUR")
        ttk.Combobox(
            toolbar,
            textvariable=self.market,
            values=["BTC-EUR", "ETH-EUR"],
            state="readonly",
            width=14,
        ).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Refresh actual data", command=self.refresh).pack(
            side="left", padx=5
        )
        self.account = tk.StringVar()
        self.accounts = ttk.Combobox(toolbar, textvariable=self.account, state="readonly", width=28)
        self.accounts.pack(side="left", padx=5)
        self.accounts.bind("<<ComboboxSelected>>", self.select)
        self.status = tk.StringVar(value="Stopped — create an experiment to begin")
        ttk.Label(shell, textvariable=self.status, wraplength=1250).pack(fill="x", pady=12)
        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)
        analyze = ttk.Frame(self.tabs, padding=12)
        paper = ttk.Frame(self.tabs, padding=12)
        history = ttk.Frame(self.tabs, padding=12)
        settings = ttk.Frame(self.tabs, padding=12)
        for frame, title in [
            (analyze, "Analyze"),
            (paper, "Portfolio / Autopilot"),
            (history, "Prediction / Trading Journal"),
            (settings, "Backup / Diagnostics"),
        ]:
            self.tabs.add(frame, text=title)
        self.chart = tk.Canvas(analyze, bg="#091924", highlightthickness=0, height=430)
        self.chart.pack(fill="both", expand=True)
        self.data_label = tk.StringVar(value="No market observations downloaded")
        ttk.Label(analyze, textvariable=self.data_label, wraplength=1200).pack(fill="x", pady=10)
        self.summary = tk.StringVar(value="No authoritative account selected")
        ttk.Label(paper, textvariable=self.summary, wraplength=1200, font=("Helvetica", 15)).pack(
            fill="x", pady=20
        )
        create = ttk.Frame(paper)
        create.pack(fill="x")
        ttk.Label(create, text="Initial virtual capital EUR").pack(side="left")
        self.capital = tk.StringVar(value="50")
        ttk.Entry(create, textvariable=self.capital, width=16).pack(side="left", padx=10)
        ttk.Button(
            create,
            text="Create new experiment",
            command=lambda: self.action(lambda: self.c.create(self.capital.get())),
        ).pack(side="left")
        manual = ttk.Frame(paper)
        manual.pack(fill="x", pady=12)
        ttk.Label(manual, text="Manual base-asset quantity").pack(side="left")
        self.quantity = tk.StringVar(value="")
        ttk.Entry(manual, textvariable=self.quantity, width=20).pack(side="left", padx=8)
        ttk.Button(
            manual,
            text="PAPER BUY",
            command=lambda: self.action(lambda: self.c.manual("BUY", self.quantity.get())),
        ).pack(side="left", padx=4)
        ttk.Button(
            manual,
            text="PAPER SELL owned inventory",
            command=lambda: self.action(lambda: self.c.manual("SELL", self.quantity.get())),
        ).pack(side="left", padx=4)
        controls = ttk.Frame(paper)
        controls.pack(fill="x", pady=20)
        ttk.Button(
            controls,
            text="Start / Resume experimental PAPER",
            command=lambda: self.action(self.c.start),
        ).pack(side="left", padx=5)
        ttk.Button(controls, text="Pause", command=self.pause).pack(side="left", padx=5)
        ttk.Button(controls, text="Emergency stop", command=self.kill).pack(side="left", padx=5)
        ttk.Label(
            paper,
            text=(
                "The session checks every 60 seconds and evaluates newly observed H1 bars. "
                "A valid signal may produce NO_TRADE.\n"
                "Orders require independent risk approval and eligible future closed bars.\n"
                "Sleep, process loss or network gaps suspend the session; no catch-up fills.\n"
                "Gaussian returns are assumed. The model is not empirically calibrated."
            ),
            wraplength=1200,
        ).pack(fill="x", pady=15)
        self.journal = tk.Text(
            history,
            bg="#091924",
            fg="#dce6ed",
            insertbackground="#dce6ed",
            wrap="word",
            font=("Menlo", 11),
        )
        self.journal.pack(fill="both", expand=True)
        ttk.Button(settings, text="Export encrypted desktop experiment", command=self.export).pack(
            anchor="w", pady=10
        )
        ttk.Button(
            settings, text="Restore encrypted desktop experiment", command=self.restore
        ).pack(anchor="w", pady=10)
        ttk.Label(
            settings,
            text=(
                "Journal: macOS Keychain + AES-GCM. Backup: password-derived key.\n"
                "Desktop and Android backups currently differ; no automatic device sync.\n"
                "No actual money, SHORT inventory, leverage or AI Analyst is enabled here."
            ),
            wraplength=1200,
        ).pack(anchor="w", pady=20)
        self.chart.bind("<Configure>", lambda event: self.draw_chart())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.update()
        self.root.after(60000, self.tick)

    def action(self, fn: Callable[[], Any]) -> None:
        if self.busy:
            return
        self.busy = True
        self.status.set("Working — public data / encrypted journal")
        future = self.pool.submit(fn)

        def finish() -> None:
            if not future.done():
                self.root.after(50, finish)
                return
            self.busy = False
            try:
                future.result()
            except Exception as error:
                self.c.running = False
                self.c.message = "UNAVAILABLE: " + str(error)
                messagebox.showerror("Pocket Alpha — operation unavailable", str(error))
            self.update()

        self.root.after(50, finish)

    def refresh(self) -> None:
        if self.c.running:
            return
        self.c.market = self.market.get()
        self.action(self.c.refresh)

    def select(self, event: Any = None) -> None:
        values = self.c.store.accounts()
        index = self.accounts.current()
        if index >= 0:
            self.action(lambda: self.c.select(values[index][0]))

    def control(self, fn: Callable[[], Any]) -> None:
        self.c.interrupt.set()

        def commit() -> None:
            if self.busy:
                self.root.after(100, commit)
            else:
                self.action(fn)

        commit()

    def pause(self) -> None:
        self.control(self.c.pause)

    def kill(self) -> None:
        self.control(self.c.kill)

    def tick(self) -> None:
        if self.c.running and not self.busy:
            self.action(self.c.poll)
        self.root.after(60000, self.tick)

    def update(self) -> None:
        self.status.set(self.c.message)
        values = self.c.store.accounts()
        self.accounts["values"] = [label for _, label in values]
        for i, (namespace, _) in enumerate(values):
            if namespace == self.c.namespace:
                self.accounts.current(i)
        self.market.set(self.c.market)
        if self.c.bars:
            last = self.c.bars[-1]
            self.data_label.set(
                f"{last['market_id']} · {last['close']} EUR · closed {last['close_time']}\n"
                f"Received {last['received_at']} · actual Coinbase H1; historical close proxy"
            )
        if self.c.engine:
            state = self.c.engine.state()
            p = state.portfolio
            with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
                available_cash = p.cash - p.reserved_cash
            self.summary.set(
                f"PAPER · {state.status} · Monitoring: {self.c.running}; "
                f"automatic entries: {self.c.automatic}\n"
                f"Cash {p.cash} EUR · "
                f"available {available_cash} · reserved {p.reserved_cash}\n"
                f"Equity {p.equity} EUR · quantity {p.quantity} · cost basis {p.cost_basis}\n"
                f"Realized {state.realized_pnl} · unrealized {state.unrealized_pnl} · "
                f"fees {state.total_fees}\nOrders {len(state.orders)} · "
                f"fills {len(state.fills)} · last mark {state.last_close}"
            )
            self.journal.configure(state="normal")
            self.journal.delete("1.0", "end")
            for decision in self.c.engine.decisions[-100:][::-1]:
                self.journal.insert("end", json.dumps(decision, indent=2) + "\n\n")
            for fill in state.fills[-100:]:
                self.journal.insert("end", fill.model_dump_json() + "\n")
            self.journal.configure(state="disabled")
        self.draw_chart()

    def draw_chart(self) -> None:
        canvas = self.chart
        canvas.delete("all")
        bars = self.c.bars[-60:]
        if not bars:
            return
        width = max(canvas.winfo_width(), 600)
        height = max(canvas.winfo_height(), 250)
        high = max(float(str(b["high"])) for b in bars)
        low = min(float(str(b["low"])) for b in bars)
        span = max(high - low, 1e-12)
        step = (width - 100) / len(bars)

        def y(v: object) -> float:
            return 25 + (high - float(str(v))) / span * (height - 65)

        for i, b in enumerate(bars):
            x = 15 + (i + 0.5) * step
            color = "#18cfa2" if float(str(b["close"])) >= float(str(b["open"])) else "#f45c77"
            canvas.create_line(x, y(b["high"]), x, y(b["low"]), fill=color)
            canvas.create_rectangle(
                x - step * 0.30,
                min(y(b["open"]), y(b["close"])),
                x + step * 0.30,
                max(y(b["close"]), y(b["open"]) + 1),
                fill=color,
                outline=color,
            )
        canvas.create_text(width - 75, 25, text=f"{high:.5g}", fill="#a5b7c8", anchor="w")
        canvas.create_text(width - 75, height - 40, text=f"{low:.5g}", fill="#a5b7c8", anchor="w")

    def export(self) -> None:
        if not self.c.namespace:
            return
        password = simpledialog.askstring("Encrypted backup", "Password (12+ characters)", show="*")
        path = filedialog.asksaveasfilename(
            defaultextension=".pad", initialfile="PocketAlpha-desktop-experiment.pad"
        )
        if password and path:
            self.action(
                lambda: Path(path).write_bytes(self.c.store.backup(str(self.c.namespace), password))
            )

    def restore(self) -> None:
        if self.c.running:
            return
        path = filedialog.askopenfilename(filetypes=[("Desktop encrypted experiment", "*.pad")])
        if not path:
            return
        password = simpledialog.askstring("Restore", "Backup password", show="*")
        if password:

            def run() -> None:
                p = Path(path)
                if p.stat().st_size > 64 * 1024 * 1024 + 48:
                    raise ValueError("Backup exceeds budget")
                self.c.select(self.c.store.restore(p.read_bytes(), password))

            self.action(run)

    def close(self) -> None:
        if self.busy:
            self.c.interrupt.set()
            self.root.after(200, self.close)
            return
        if self.c.running:
            self.c.interrupt.set()
            self.action(self.c.pause)
            self.root.after(100, self.close)
            return
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    if args.diagnose:
        import platform

        import cryptography
        import pydantic

        from pocket_alpha.portable.intelligence import MODEL_VERSION

        print(
            json.dumps(
                dict(
                    python=platform.python_version(),
                    crypto=cryptography.__version__,
                    pydantic=pydantic.__version__,
                    model=MODEL_VERSION,
                    frozen=bool(getattr(sys, "frozen", False)),
                    real_money_enabled=False,
                )
            )
        )
        return
    root = tk.Tk()
    if args.smoke:
        import tempfile

        store = DesktopStore(Path(tempfile.mkdtemp(prefix="pa-desktop-smoke-")), key=b"S" * 32)
    else:
        location = args.data_dir or Path.home() / "Library/Application Support/PocketAlpha"
        try:
            store = DesktopStore(location)
        except Exception as error:
            messagebox.showerror("Pocket Alpha — secure storage unavailable", str(error))
            root.destroy()
            return
    app = Application(root, Controller(store))
    if not args.smoke:
        root.after(100, app.refresh)
    if args.smoke:
        root.title("Pocket Alpha — automated smoke test, disposable data")
    if args.smoke:
        root.after(2500, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
