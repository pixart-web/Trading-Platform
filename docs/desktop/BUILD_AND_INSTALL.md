# Pocket Alpha PAPER 0.2 — macOS

This standalone experimental host bundles Python, Tk, TLS certificates and the shared Python
financial engine. No developer Python, Pocket Alpha server, Docker or exchange credentials
are needed. Internet is required for public Coinbase observations. Real-money execution is
absent. It is not the full 28-area product; see the functional audit.

## Install and test

Download the DMG attached to the PAPER 0.2 prerelease. Verify its SHA-256 against SHA256SUMS.
Open it and drag Pocket Alpha PAPER.app to Applications. This preview is ad-hoc signed,
not Developer-ID signed/notarised. macOS may require explicit approval in Privacy & Security
for this downloaded application; do not disable Gatekeeper globally.

The locally built arm64 DMG is tested on this Mac, macOS 27.2.1, and conservatively declares
that minimum OS because the bundled Homebrew Python/Tk libraries require macOS 27. A CI build
on macos-15 is separately qualified for its runner/architecture; do not relabel this local
binary as universal or Intel-compatible. Read build-info.json for architecture/OS/revision.

1. Open the app and confirm actual BTC-EUR H1 observations arrive.
2. Select Portfolio / Autopilot. Create a new experiment with 50 virtual EUR.
3. Press Start / Resume experimental PAPER. Inspect actual poll time and explained decision
   in Prediction / Trading Journal. NO_TRADE is legitimate; a starting balance does not
   guarantee an order. Orders must pass risk and await future complete H1 bars.
4. Keep the Mac awake, app running and internet connected. Pause before sleeping/closing;
   network gaps above 120 seconds suspend execution. No historical catch-up fills occur.
5. Export an encrypted desktop backup using a strong password. Android backups differ;
   do not use them interchangeably. Keep the password: there is no recovery service.

Account storage: ~/Library/Application Support/PocketAlpha, AES-GCM with a device key held
in Keychain by a bundled Security-framework helper. Never remove this data or its Keychain
item as an update procedure. Back up before replacing the app. Existing coherent whole-store
rollback is not prevented; this is not a hardware-attested ledger.

## Rebuild

Use Python 3.12 with working native Tk, Swift/Xcode CLI tools and Git. From repository root:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock -r desktop/requirements.lock
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python desktop/build_macos.py
```

The build stamps revision, dirty state, code/environment hashes, architecture and conservative
minimum macOS. It performs ad-hoc codesign verification and generates dist/PocketAlpha-PAPER-
0.2-<architecture>.dmg. Release qualification additionally runs packaged --diagnose, --smoke,
actual-data controller checks and hdiutil verify. Clean source and no developer PYTHONPATH are
required for the final candidate. No signing identity/secrets are committed.
