# Experimental PAPER session — 0.2

The 0.2 source adds an explicit user-started foreground session: experimental single-market
EUR spot LONG simulation. Full PAPER_AUTOPILOT_READY=NO: physical endurance and economic
model validation remain absent. This is not production Autopilot or live execution.

PaperSessionService polls actual Coinbase public H1 observations once per minute. Shared
Python historical-drift-normal-1 runs in Chaquopy: received market observations → immutable
uncalibrated forecast → qualified native SMA trend/directional review → portfolio sizing →
independent ledger risk → pending simulated order → eligible future full H1 bar.
Decisions and later outcomes are encrypted and chained separately from financial events.
The same portable Python forecast module runs in macOS; Android financial/strategy projections
are compared to original Python oracle fixtures, including a 50-EUR experiment.

Start/resume reconciles financial/research state and cancels recovered pending orders.
Manual order monitoring retains only the just-approved matching order and never creates
automatic entries. Pause cancels pending simulation; Kill permanently halts the experiment.
Neither liquidates inventory or guarantees bounded loss. Ordinary manual-monitor completion
ends the session. Notification visibility and explicit controls are part of the UI.

Polling gaps above 120 seconds, stale feeds, dependencies, task removal or restart suspend
execution and require explicit resume. A bar first observed over 90 seconds after close
cannot fill pending orders. Late observations may inform current research/marks, never
backdated forecasts or missed-period fills. The foreground service is specialUse,
non-exported and START_NOT_STICKY, with no reboot/restart auto execution. It does not guarantee
survival under Doze, force-stop, network loss or Redmi power management. WorkManager is not
a trading clock. Physical battery, thermal and endurance acceptance remain pending.

New immutable local-public-paper-2 accounts use a 10,800-second order lifetime and observed
mark UTC daily rollover. Old account semantics remain unchanged; create a new experiment to
adopt the corrected policy, preserving old balances/history. Room v1→v2 migration is additive.
No arbitrary reset, USD conversion, broker credentials, withdrawals or live orders are added.

The baseline uses 60–121 actual observations and a stationary Gaussian return assumption.
It is not promoted, calibrated or validated for profitability. NO_TRADE is valid, must expose
its real reason, and does not prove a healthy loop unless actual poll/decision times advance.
Outcome evaluation uses the first available H1 close at/after expiry: delayed observations
are descriptive proxies rather than exact-horizon calibration evidence. Full gaps are audited
in [the product comparison](../audit/FUNCTIONAL_AUDIT_2026_11_30.md).
