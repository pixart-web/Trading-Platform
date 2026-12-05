"""Native dark observation terminal; shared Python values, no PAPER controller access."""

import json
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from tkinter import ttk
from typing import Any

from pocket_alpha.portable.market_observations import dispatch


class MarketView:
    def __init__(self, parent: ttk.Frame):
        self.parent = parent
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.data: dict[str, Any] = {}
        self.venue = tk.StringVar(value="coinbase")
        self.base = tk.StringVar(value="BTC")
        self.frame = tk.StringVar(value="1h")
        self.live = tk.BooleanVar(value=False)
        self.receipt: str | None = None
        self.generation = 0
        self.last_check = 0.0
        controls = ttk.Frame(parent)
        controls.pack(fill="x", pady=(0, 12))
        for variable, values, width in [
            (self.venue, ["coinbase", "binance", "kucoin"], 12),
            (self.base, ["BTC", "ETH", "SOL", "XRP", "ADA", "AVAX"], 8),
            (self.frame, ["1m", "5m", "15m", "1h", "1d"], 7),
        ]:
            box = ttk.Combobox(
                controls, textvariable=variable, values=values, state="readonly", width=width
            )
            box.pack(side="left", padx=(0, 10))
            box.bind("<<ComboboxSelected>>", self.changed)
        self.refresh_button = ttk.Button(
            controls, text="Refresh observations", command=self.refresh
        )
        self.refresh_button.pack(side="left")
        ttk.Checkbutton(
            controls, text="Auto-refresh / 10s between checks", variable=self.live
        ).pack(side="right")
        self.metrics = tk.StringVar(
            value="Select Refresh observations to load actual public data. No order authority."
        )
        ttk.Label(parent, textvariable=self.metrics, font=("Menlo", 12), wraplength=1250).pack(
            fill="x", pady=(0, 12)
        )
        main = ttk.Frame(parent)
        main.pack(fill="both", expand=True)
        self.chart = tk.Canvas(
            main, bg="#121a25", highlightthickness=1, highlightbackground="#283646", height=300
        )
        self.chart.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.chart.bind("<Configure>", lambda event: self.draw())
        self.book = ttk.Treeview(
            main, columns=("side", "price", "size"), show="headings", height=16
        )
        for column, width in [("side", 50), ("price", 125), ("size", 120)]:
            self.book.heading(column, text=column.upper())
            self.book.column(column, width=width, stretch=False, anchor="e")
        self.book.tag_configure("ask", foreground="#f48795")
        self.book.tag_configure("bid", foreground="#53d2b0")
        self.book.pack(side="right", fill="y")
        self.status = tk.StringVar(
            value="REST snapshots / not tick-by-tick streaming / auto-refresh paused"
        )
        ttk.Label(parent, textvariable=self.status, wraplength=1250).pack(fill="x", pady=12)
        lower = ttk.Frame(parent)
        lower.pack(fill="x")
        self.pulse = tk.StringVar(value="MARKET PULSE / source pending")
        self.fx = tk.StringVar(value="FX / ECB daily reference pending")
        ttk.Label(lower, textvariable=self.pulse, wraplength=600, foreground="#53d2b0").pack(
            side="left", fill="x", expand=True
        )
        ttk.Label(lower, textvariable=self.fx, wraplength=550).pack(
            side="right", fill="x", expand=True
        )
        self.news = tk.StringVar(
            value="Official Fed news pending; not a global newswire or earnings calendar"
        )
        ttk.Label(parent, textvariable=self.news, wraplength=1250).pack(fill="x", pady=12)
        ttk.Label(
            parent,
            text=(
                "COVERAGE / Crypto spot: public reads. FX: daily reference only. "
                "Stocks/ETFs/indices/commodities/futures/options need a qualified provider.\n"
                "Existing SEC fundamentals/13F and derivative context are separate. "
                "XTB API discontinued14 March2025. No real-money execution. "
                "Research venue selection does not change the Coinbase EUR PAPER feed."
            ),
            wraplength=1250,
            foreground="#e7b45b",
        ).pack(fill="x", pady=(0, 8))
        sources = ttk.Frame(parent)
        sources.pack(fill="x")
        ttk.Button(sources, text="Official ECB source", command=self.open_ecb).pack(side="left")
        ttk.Button(sources, text="Latest official Fed release", command=self.open_news).pack(
            side="left", padx=10
        )
        parent.after(1000, self.tick)

    def open_ecb(self) -> None:
        webbrowser.open("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml")

    def open_news(self) -> None:
        items = ((self.data.get("news") or {}).get("news") or {}).get("items", [])
        if items:
            webbrowser.open(str(items[0]["url"]))

    def changed(self, event: Any = None) -> None:
        self.generation += 1
        self.data = {}
        self.receipt = None
        self.metrics.set("Selection changed; awaiting this market's observations")
        self.book.delete(*self.book.get_children())
        self.draw()
        if not self.busy:
            self.refresh()

    def refresh(self) -> None:
        if self.busy:
            return
        self.busy = True
        self.refresh_button.configure(state="disabled")
        venue, base, frame = self.venue.get(), self.base.get(), self.frame.get()
        symbol = base + ("-EUR" if venue == "coinbase" else "-USDT")
        generation = self.generation
        self.status.set("Reading bounded public sources; no order or account access")

        def load() -> dict[str, Any]:
            return {
                action: json.loads(
                    dispatch(
                        json.dumps(dict(action=action, venue=venue, symbol=symbol, timeframe=frame))
                    )
                )
                for action in ("snapshot", "history", "overview", "reference", "news")
            }

        future = self.pool.submit(load)

        def finish() -> None:
            if not future.done():
                self.parent.after(100, finish)
                return
            self.busy = False
            self.refresh_button.configure(state="normal")
            if generation != self.generation:
                self.refresh()
                return
            try:
                self.data = future.result()
                self.render(symbol)
            except Exception:
                self.data = {}
                self.receipt = None
                self.metrics.set("SOURCE UNAVAILABLE / no substitute observations")
                self.book.delete(*self.book.get_children())
                self.draw()
            self.last_check = datetime.now(UTC).timestamp()

        self.parent.after(100, finish)

    def render(self, symbol: str) -> None:
        snapshot = self.data["snapshot"]
        stats, ticker, book = (snapshot.get(key) or {} for key in ("stats", "ticker", "book"))
        self.receipt = book.get("received_at")
        self.metrics.set(
            f"{symbol}   LAST {ticker.get('last', '—')}   "
            f"24H {stats.get('change_pct', '—')}%   "
            f"VOLUME {stats.get('volume_base', '—')} {self.base.get()}   "
            f"SPREAD {book.get('spread_bps', '—')} bps"
        )
        self.book.delete(*self.book.get_children())
        for key, tag in [("asks", "ask"), ("bids", "bid")]:
            levels = book.get(key, [])[:8]
            for level in reversed(levels) if key == "asks" else levels:
                self.book.insert(
                    "", "end", values=(tag.upper(), level["price"], level["quantity"]), tags=(tag,)
                )
        self.pulse.set(
            "24H / "
            + "   ".join(
                base + " " + (self.data["overview"].get(base) or {}).get("change_pct", "—") + "%"
                for base in ("BTC", "ETH", "SOL", "XRP", "ADA", "AVAX")
            )
        )
        reference = self.data["reference"].get("reference") or {}
        self.fx.set(
            "ECB "
            + reference.get("fixing_date", "unavailable")
            + " / "
            + "   ".join(
                "EUR/" + row["currency"] + " " + row["per_eur"]
                for row in reference.get("rates", [])
                if row["currency"] in {"USD", "GBP", "CHF"}
            )
            + "\nReference units per EUR, not tradable bid/ask"
        )
        items = (self.data["news"].get("news") or {}).get("items", [])
        self.news.set(
            "OFFICIAL FED RELEASES\n"
            + (
                "\n".join(row["published_at"][:10] + " / " + row["title"] for row in items[:3])
                or "Unavailable"
            )
        )
        self.draw()

    def draw(self) -> None:
        self.chart.delete("all")
        bars = ((self.data.get("history") or {}).get("history") or {}).get("candles", [])[-100:]
        if not bars:
            self.chart.create_text(
                24,
                30,
                anchor="nw",
                fill="#9aabbe",
                text="PRICE / VOLUME\nAwaiting validated source observations",
                font=("Helvetica", 12),
            )
            return
        width, height = max(300, self.chart.winfo_width()), max(260, self.chart.winfo_height())
        low, high = min(float(b["low"]) for b in bars), max(float(b["high"]) for b in bars)
        spread = max(high - low, abs(high) * 0.00001)

        def y(value: str) -> float:
            return 25 + (high - float(value)) / spread * (height - 110)

        for i in range(5):
            at = 25 + i * (height - 110) / 4
            self.chart.create_line(65, at, width - 15, at, fill="#243243")
            self.chart.create_text(
                8,
                at,
                anchor="w",
                text=f"{high - i * spread / 4:,.3f}",
                fill="#9aabbe",
                font=("Menlo", 8),
            )
        step = (width - 85) / len(bars)
        volume = max(float(b["volume"]) for b in bars) or 1
        for i, bar in enumerate(bars):
            x = 70 + (i + 0.5) * step
            color = "#27c5a1" if float(bar["close"]) >= float(bar["open"]) else "#ed6a7c"
            self.chart.create_line(x, y(bar["high"]), x, y(bar["low"]), fill=color)
            self.chart.create_rectangle(
                x - step * 0.3,
                min(y(bar["open"]), y(bar["close"])),
                x + step * 0.3,
                max(y(bar["open"]), y(bar["close"])) + 1,
                fill=color,
                outline="",
            )
            self.chart.create_rectangle(
                x - step * 0.3,
                height - 24 - float(bar["volume"]) / volume * 50,
                x + step * 0.3,
                height - 24,
                fill=color,
                outline="",
            )
        self.chart.create_text(
            70,
            height - 10,
            anchor="w",
            text=bars[0]["open_time"][:16],
            fill="#9aabbe",
            font=("Menlo", 8),
        )
        self.chart.create_text(
            width - 15,
            height - 10,
            anchor="e",
            text=bars[-1]["close_time"][:16] + " UTC",
            fill="#9aabbe",
            font=("Menlo", 8),
        )

    def tick(self) -> None:
        if not self.busy:
            age = (
                int((datetime.now(UTC) - datetime.fromisoformat(self.receipt)).total_seconds())
                if self.receipt
                else None
            )
            label = "unavailable" if age is None else f"{max(0, age)}s since receipt"
            stale = " / STALE" if age is not None and age > 30 else ""
            mode = "polling enabled" if self.live.get() else "auto-refresh paused"
            self.status.set(f"BOOK / {label}{stale} · top20 snapshot, not total liquidity · {mode}")
        if (
            self.live.get()
            and self.parent.winfo_viewable()
            and not self.busy
            and datetime.now(UTC).timestamp() - self.last_check >= 10
        ):
            self.refresh()
        self.parent.after(1000, self.tick)
