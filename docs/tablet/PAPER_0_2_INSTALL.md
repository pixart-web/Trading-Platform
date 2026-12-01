# Pocket Alpha Tablet — experimental PAPER 0.2

Install the debug APK from the PAPER 0.2 GitHub prerelease, never the androidTest or unsigned
release APK. Minimum Android 8 / API 26; target API 36; arm64-v8a (Redmi Pad 2) and x86_64.
The Redmi has not been physically tested. This is not a Play Store release.

1. Export a password-encrypted backup from the old application first. Keep its password.
2. Download PocketAlpha-Tablet-PAPER-0.2-debug.apk on the tablet. Permit installation from
   that browser/file manager when Android requests it, then open the APK and install.
3. Open Local workspace directly. No login, Mac, Hetzner, backend or exchange key is required.
   Internet is needed for actual public Coinbase observations.
4. Wait for Provider response verified. Create a NEW PAPER 0.2 experiment with 50 virtual EUR.
   Old accounts/history retain immutable policy and are not reset, converted or upgraded.
5. Press Start / Resume experimental PAPER and allow the visible notification. Check Last
   actual check and Latest recorded PAPER forecast. Decisions and reasons are persisted.
   NO_TRADE is valid; no signal or profit is guaranteed. This is H1 observation / 4H forecasting,
   not a minute-by-minute scalper. Pending orders require an eligible future full H1 bar.
6. Pause before changing accounts; Emergency stop permanently halts that experiment. Neither
   button liquidates existing inventory. Export backups periodically and before updating.

Do not uninstall/clear application data to solve an update signature mismatch: doing so loses
the device key. The 0.2 APK must share the installed preview signing certificate to update in
place; otherwise preserve a verified portable backup and use the explicit migration procedure.
Android keystore loss makes device-bound ciphertext unreadable; portable backups use their own
password-derived key. Android and desktop portable formats are currently different.

A foreground notification makes the running simulation visible, but Android/Redmi may suspend
or terminate it. Keep network available and inspect actual check times. Gaps above 120 seconds,
stale data and process loss require explicit resume. No missed-period fills are reconstructed.
Physical battery/thermal, sleep/Doze and two-day endurance acceptance remain pending.

The old Preview 0.1 had no automatic loop/forecaster and its one-hour H1 pending lifetime could
not reach an eligible full bar. New accounts use three hours and observed-mark UTC rollover.
No real-money execution or withdrawals exist; probabilities are uncalibrated model assumptions.
The full product remains incomplete: see ../audit/FUNCTIONAL_AUDIT_2026_11_30.md.
