"""Native dark observation terminal; shared Python values, no PAPER controller access."""

import json
import tkinter as tk
import webbrowser
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from tkinter import filedialog, ttk
from typing import Any

from pocket_alpha.portable.charting import annotation_projection
from pocket_alpha.portable.market_observations import dispatch


class MarketView:
    def __init__(self, parent: ttk.Frame, records: Callable[[], dict[str, Any]] | None = None):
        self.imported_records: dict[str, Any] | None = None
        self.records = records
        self.annotations: dict[str, Any] = {}
        self.count = 100
        self.offset = 0
        self.cursor: int | None = None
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
        layer_bar = ttk.Frame(parent)
        layer_bar.pack(fill="x", pady=(0, 6))
        self.layers = {
            kind: tk.BooleanVar(value=kind in {"SMA", "EMA", "RSI", "STRUCTURE"})
            for kind in (
                "SMA",
                "EMA",
                "BOLLINGER",
                "RSI",
                "MACD",
                "ATR",
                "STRUCTURE",
                "TRENDS",
                "PATTERNS",
            )
        }
        for kind, layer_value in self.layers.items():
            ttk.Checkbutton(layer_bar, text=kind, variable=layer_value, command=self.draw).pack(
                side="left", padx=3
            )
        plan_bar = ttk.Frame(parent)
        plan_bar.pack(fill="x", pady=(0, 6))
        self.plan = {kind: tk.StringVar() for kind in ("ENTRY", "EXIT", "STOP_LOSS", "TAKE_PROFIT")}
        for kind, variable in self.plan.items():
            ttk.Label(plan_bar, text=kind).pack(side="left", padx=3)
            ttk.Entry(plan_bar, textvariable=variable, width=10).pack(side="left")
        ttk.Button(plan_bar, text="Apply plan / recorded PAPER", command=self.project).pack(
            side="left", padx=8
        )
        ttk.Button(plan_bar, text="Clear drawings", command=self.clear_annotations).pack(
            side="left"
        )
        record_bar = ttk.Frame(parent)
        record_bar.pack(fill="x", pady=(0, 5))
        ttk.Button(record_bar, text="Import chart record JSON", command=self.import_record).pack(
            side="left"
        )
        ttk.Button(
            record_bar, text="Export recorded PAPER chart JSON", command=self.export_record
        ).pack(side="left", padx=8)
        self.chart_info = tk.StringVar(value="Advanced chart awaiting source")
        ttk.Label(parent, textvariable=self.chart_info, wraplength=1250).pack(fill="x", pady=(0, 6))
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
        self.chart.bind("<MouseWheel>", self.zoom)
        self.chart.bind("<Motion>", self.hover)
        self.chart.bind("<ButtonPress-1>", self.start_drag)
        self.chart.bind("<B1-Motion>", self.pan)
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

    def import_record(self) -> None:
        filename = filedialog.askopenfilename(filetypes=[("Chart record JSON", "*.json")])
        if not filename:
            return
        try:
            with open(filename, "rb") as stream:
                payload = stream.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("Record too large")
            value = json.loads(payload)
            self.imported_records = (
                value if "fills" in value or "forecast" in value else dict(forecast=value)
            )
            self.project()
        except Exception:
            self.chart_info.set("Invalid recorded chart JSON")

    def export_record(self) -> None:
        try:
            value = self.records() if self.records else {}
            if not value:
                self.chart_info.set("No selected recorded PAPER evidence to export")
                return
            filename = filedialog.asksaveasfilename(
                defaultextension=".json", initialfile="PocketAlpha-recorded-chart.json"
            )
            if filename:
                with open(filename, "w") as stream:
                    json.dump(value, stream)
        except Exception:
            self.chart_info.set("Record export unavailable; financial journal unchanged")

    def clear_annotations(self) -> None:
        self.annotations = {}
        self.draw()

    def project(self) -> None:
        try:
            record = (
                self.imported_records
                if self.imported_records is not None
                else (self.records() if self.records else {})
            )
            market = self.base.get() + ("-EUR" if self.venue.get() == "coinbase" else "-USDT")
            if self.venue.get() != "coinbase":
                record = {}
            else:
                if record.get("forecast") and record["forecast"]["market_id"] != market:
                    record.pop("forecast")
                record["fills"] = [f for f in record.get("fills", []) if f["market_id"] == market]
            request = dict(
                market_id=market,
                source=self.venue.get() + "-public",
                as_of=datetime.now(UTC).isoformat(),
                plan={key: v.get() for key, v in self.plan.items() if v.get()},
                **record,
            )
            self.annotations = json.loads(annotation_projection(json.dumps(request)))
            self.draw()
        except Exception:
            self.annotations = {}
            self.chart_info.set("Record/plan unavailable or mismatched; no substitute projection")

    def zoom(self, event: Any) -> None:
        self.count = max(20, min(240, self.count + (-10 if event.delta > 0 else 10)))
        self.draw()

    def start_drag(self, event: Any) -> None:
        self.drag_x = event.x
        self.drag_offset = self.offset

    def pan(self, event: Any) -> None:
        self.offset = max(
            0,
            min(
                max(0, len(self.chart_bars()) - self.count),
                self.drag_offset + int((self.drag_x - event.x) / 5),
            ),
        )
        self.draw()

    def chart_bars(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = ((self.data.get("chart") or {}).get("history") or {}).get(
            "candles", []
        )
        return result

    def hover(self, event: Any) -> None:
        bars = self.chart_bars()
        end = max(0, len(bars) - self.offset)
        start = max(0, end - self.count)
        if end > start:
            self.cursor = min(
                end - 1,
                max(
                    start,
                    start
                    + int((event.x - 65) / max(1, self.chart.winfo_width() - 85) * (end - start)),
                ),
            )
            bar = bars[self.cursor]
            self.chart_info.set(
                f"{bar['open_time']} UTC / O {bar['open']} H {bar['high']} "
                f"L {bar['low']} C {bar['close']} V {bar['volume']}"
            )
            self.draw()

    def changed(self, event: Any = None) -> None:
        self.generation += 1
        self.data = {}
        self.annotations = {}
        self.count = 100
        self.offset = 0
        self.cursor = None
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
                for action in ("snapshot", "chart", "overview", "reference", "news")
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
        chart = (self.data.get("chart") or {}).get("chart") or {}
        mtf = chart.get("multi_timeframe") or {}
        self.chart_info.set(
            "Structure "
            + chart.get("state", "unavailable")
            + " / H1-D1 "
            + mtf.get("agreement", "unavailable")
            + " / reconstructed history, available "
            + chart.get("available_at", "—")
        )
        self.draw()

    def draw(self) -> None:
        self.chart.delete("all")
        all_bars = self.chart_bars()
        end = max(0, len(all_bars) - self.offset)
        start = max(0, end - self.count)
        bars = all_bars[start:end]
        chart = (self.data.get("chart") or {}).get("chart") or {}
        oscillators = [kind for kind in ("RSI", "MACD", "ATR") if self.layers[kind].get()]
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
        manual = [float(level["price"]) for level in self.annotations.get("levels", [])]
        if manual:
            low = min(low, *manual)
            high = max(high, *manual)
        spread = max(high - low, abs(high) * 0.00001)
        price_height = height * 0.51 if oscillators else height - 110

        def y(value: str) -> float:
            return 25 + (high - float(value)) / spread * price_height

        for i in range(5):
            at = 25 + i * price_height / 4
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
                (height * 0.64 if oscillators else height - 24)
                - float(bar["volume"]) / volume * 35,
                x + step * 0.3,
                (height * 0.64 if oscillators else height - 24),
                fill=color,
                outline="",
            )

        def cx(index: int) -> float:
            return 70 + (index - start + 0.5) * step

        def position(time: str) -> int:
            return next((i for i, b in enumerate(all_bars) if b["open_time"] == time), -1)

        for indicator in chart.get("indicators", []):
            kind = indicator["kind"]
            if kind not in self.layers or not self.layers[kind].get():
                continue
            names = [feature["name"] for feature in indicator["points"][-1]["features"]]
            selected = indicator["points"][start:end]
            common = [
                float(f["value"])
                for row in selected
                for f in row["features"]
                if f["value"] is not None
            ]
            for k, name in enumerate(names):
                if kind == "BOLLINGER" and name == "bandwidth":
                    continue
                values = [
                    next(
                        (
                            float(f["value"])
                            for f in row["features"]
                            if f["name"] == name and f["value"] is not None
                        ),
                        None,
                    )
                    for row in indicator["points"]
                ]
                color = ["#e7b45b", "#7ba7e7", "#b89ef2"][k % 3]
                overlay = kind in {"SMA", "EMA", "BOLLINGER"}
                if not overlay and kind not in oscillators:
                    continue
                top = height * 0.70 + (
                    oscillators.index(kind) if not overlay else 0
                ) * height * 0.24 / max(1, len(oscillators))
                strip = height * 0.24 / max(1, len(oscillators))
                lower, upper = (
                    (0.0, 100.0)
                    if kind == "RSI"
                    else (min(common, default=0), max(common, default=1))
                )

                def ordinate(
                    value: float,
                    overlay: bool = overlay,
                    top: float = top,
                    upper: float = upper,
                    lower: float = lower,
                    strip: float = strip,
                ) -> float:
                    return (
                        y(str(value))
                        if overlay
                        else top + 10 + (upper - value) / max(upper - lower, 1e-20) * (strip - 15)
                    )

                points = []
                for i in range(start, end):
                    sample = values[i]
                    if sample is not None:
                        points.extend([cx(i), ordinate(sample)])
                if len(points) >= 4:
                    self.chart.create_line(*points, fill=color, width=1)
                if not overlay and k == 0:
                    self.chart.create_text(
                        8, top, anchor="nw", text=kind, fill="#9aabbe", font=("Menlo", 8)
                    )
        if self.layers["STRUCTURE"].get():
            for level in chart.get("levels", []):
                first = max(start, position(level["start"]))
                if first < end:
                    self.chart.create_line(
                        cx(first),
                        y(level["price"]),
                        width - 15,
                        y(level["price"]),
                        fill="#53d2b0" if level["kind"] == "SUPPORT" else "#ed6a7c",
                        dash=(4, 3),
                    )
            for point in chart.get("pivots", []):
                i = position(point["confirmed_on"])
                if start <= i < end:
                    self.chart.create_text(
                        cx(i),
                        y(point["price"]) - 8,
                        text=point["relation"],
                        fill="#9aabbe",
                        font=("Menlo", 8),
                    )
            for event in chart.get("breaks", []):
                i = position(event["bar_open"])
                if start <= i < end:
                    self.chart.create_text(
                        cx(i),
                        y(all_bars[i]["close"]) - 18,
                        text=event["kind"],
                        fill="#e7b45b",
                        font=("Menlo", 8),
                    )
        if self.layers["TRENDS"].get():
            for guide in chart.get("trendlines", []):
                a, b = position(guide["start"]), position(guide["end"])
                if start <= a < b < end:
                    self.chart.create_line(
                        cx(a), y(guide["first"]), cx(b), y(guide["last"]), fill="#9aabbe"
                    )
        if self.layers["PATTERNS"].get():
            for pattern in chart.get("patterns", [])[-40:]:
                i = position(pattern["time"])
                if start <= i < end:
                    self.chart.create_text(
                        cx(i),
                        y(pattern["price"]) + 12,
                        text=pattern["kind"],
                        fill="#b89ef2",
                        font=("Menlo", 7),
                    )
        for level in self.annotations.get("levels", []):
            at_y = y(level["price"])
            self.chart.create_line(65, at_y, width - 15, at_y, fill="#e7b45b", dash=(4, 3))
            self.chart.create_text(
                70, at_y - 8, anchor="w", text="PLAN " + level["kind"], fill="#e7b45b"
            )
        for trade in self.annotations.get("trades", []):
            i = next(
                (
                    i
                    for i, b in enumerate(all_bars)
                    if b["open_time"] <= trade["time"] < b["close_time"]
                ),
                -1,
            )
            if start <= i < end:
                self.chart.create_text(
                    cx(i), y(trade["price"]), text="PAPER " + trade["side"], fill="#7ba7e7"
                )
        forecast = self.annotations.get("forecast")
        if forecast:
            left = width * 0.60
            top = 20
            box_w = width * 0.36
            box_h = 70
            low_f = min(float(forecast["low"]), float(forecast["reference"]))
            high_f = max(float(forecast["high"]), float(forecast["reference"]))
            self.chart.create_rectangle(
                left, top, left + box_w, top + box_h, fill="#121a25", outline="#283646"
            )
            self.chart.create_text(
                left + 4,
                top + 8,
                anchor="w",
                text="RECORDED " + forecast["horizon"] + " / UNCALIBRATED",
                fill="#b89ef2",
                font=("Menlo", 8),
            )

            def fy(value: str) -> float:
                return (
                    top
                    + box_h
                    - 5
                    - (float(value) - low_f) / max(high_f - low_f, 1e-20) * (box_h - 20)
                )

            for key in ("low", "expected", "high"):
                self.chart.create_line(
                    left + 4,
                    fy(forecast["reference"]),
                    left + box_w - 4,
                    fy(forecast[key]),
                    fill="#b89ef2",
                    dash=(3, 2),
                )
        if self.cursor is not None and start <= self.cursor < end:
            self.chart.create_line(
                cx(self.cursor), 25, cx(self.cursor), price_height + 25, fill="#64778c", dash=(3, 3)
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
