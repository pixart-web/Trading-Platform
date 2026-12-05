"""Reproducible local Apple-silicon bundle/DMG build; does not publish or notarize."""

import json
import platform
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def main() -> None:
    from pocket_alpha.backtesting.inputs import current_code_hash, current_environment_hash

    assets = ROOT / "build/desktop-assets"
    assets.mkdir(parents=True, exist_ok=True)
    run(
        "swiftc",
        "-target",
        f"{platform.machine()}-apple-macos14.0",
        str(ROOT / "desktop/Keychain.swift"),
        "-o",
        str(assets / "keychain"),
        "-framework",
        "Security",
    )
    info = dict(
        revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        dirty=bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
        code_tree_hash=current_code_hash(),
        environment_hash=current_environment_hash(),
        version="0.5-charting",
        architecture=platform.machine(),
        minimum_macos=platform.mac_ver()[0],
    )
    (assets / "build-info.json").write_text(json.dumps(info, indent=2))
    run(
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--icon",
        str(ROOT / "brand/pocketalpha.icns"),
        "--add-data",
        str(ROOT / "brand/pocketalpha-symbol.png") + ":.",
        "--name",
        "Pocket Alpha PAPER",
        "--osx-bundle-identifier",
        "pt.pocketalpha.desktop",
        "--paths",
        str(ROOT / "src"),
        "--add-binary",
        str(assets / "keychain") + ":.",
        "--add-data",
        str(assets / "build-info.json") + ":.",
        "--collect-data",
        "certifi",
        "--copy-metadata",
        "pocket-alpha",
        "--distpath",
        str(ROOT / "dist/macos"),
        "--workpath",
        str(ROOT / "build/macos"),
        "--specpath",
        str(ROOT / "build"),
        str(ROOT / "desktop/launcher.py"),
    )
    app = ROOT / "dist/macos/Pocket Alpha PAPER.app"
    plist = app / "Contents/Info.plist"
    with plist.open("rb") as stream:
        properties = plistlib.load(stream)
    properties.update(
        CFBundleShortVersionString="0.5",
        CFBundleVersion="6",
        NSHighResolutionCapable=True,
        LSMinimumSystemVersion=platform.mac_ver()[0],
    )
    with plist.open("wb") as stream:
        plistlib.dump(properties, stream)
    run("codesign", "--force", "--deep", "--sign", "-", str(app))
    run("codesign", "--verify", "--deep", "--strict", str(app))
    stage = ROOT / "build/dmg-stage"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    shutil.copytree(app, stage / app.name, symlinks=True)
    (stage / "Applications").symlink_to("/Applications", target_is_directory=True)
    run(
        "hdiutil",
        "create",
        "-volname",
        "PocketAlpha Advanced Charting 0.5",
        "-srcfolder",
        str(stage),
        "-ov",
        "-format",
        "UDZO",
        str(ROOT / f"dist/PocketAlpha-Charting-0.5-{platform.machine()}.dmg"),
    )


if __name__ == "__main__":
    main()
