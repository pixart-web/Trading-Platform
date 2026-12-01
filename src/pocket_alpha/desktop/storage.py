"""Local encrypted research journal. Keys are obtained through the macOS Keychain helper."""

import base64
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from pocket_alpha.desktop.engine import DesktopPaperEngine
from pocket_alpha.paper_trading.models import PaperConfig
from pocket_alpha.portable.intelligence import instant


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def device_key() -> bytes:
    helper = Path(getattr(sys, "_MEIPASS", Path(__file__).parents[3])) / "keychain"
    if not helper.is_file():
        raise RuntimeError("The signed Keychain helper is missing; journal access is blocked")
    try:
        encoded = subprocess.check_output(
            [str(helper)], stderr=subprocess.DEVNULL, timeout=30
        ).strip()
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as error:
        raise RuntimeError(
            "macOS Keychain did not grant access. Unlock the login keychain and approve "
            "Pocket Alpha's keychain request, then reopen the app. Existing data/key "
            "are preserved; do not delete them."
        ) from error
    return base64.b64decode(encoded, validate=True)


class DesktopStore:
    def __init__(self, root: Path, key: bytes | None = None) -> None:
        root.mkdir(parents=True, exist_ok=True)
        os.chmod(root, 0o700)
        self.path = root / "paper-v1.sqlite"
        self.key = key if key is not None else device_key()
        if len(self.key) != 32:
            raise ValueError("Invalid encryption key")
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, payload BLOB NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS events (account TEXT NOT NULL, "
                "sequence INTEGER NOT NULL, payload BLOB NOT NULL, PRIMARY KEY(account,sequence), "
                "FOREIGN KEY(account) REFERENCES accounts(id))"
            )
        os.chmod(self.path, 0o600)

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def encrypt(self, value: object, aad: str) -> bytes:
        nonce = os.urandom(12)
        return nonce + AESGCM(self.key).encrypt(nonce, canonical(value), aad.encode())

    def decrypt(self, value: bytes, aad: str) -> Any:
        if not 28 <= len(value) <= 8 * 1024 * 1024:
            raise ValueError("Encrypted record budget exceeded")
        return json.loads(AESGCM(self.key).decrypt(value[:12], value[12:], aad.encode()))

    def create(self, header: dict[str, Any]) -> str:
        namespace = str(uuid4())
        with self.connect() as db:
            if db.execute("SELECT count(*) FROM accounts").fetchone()[0] >= 100:
                raise ValueError("Account limit reached; history is preserved")
            db.execute(
                "INSERT INTO accounts VALUES (?,?)", (namespace, self.encrypt(header, namespace))
            )
        return namespace

    def export_plain(self, namespace: str) -> dict[str, Any]:
        with self.connect() as db:
            row = db.execute("SELECT payload FROM accounts WHERE id=?", (namespace,)).fetchone()
            if row is None:
                raise ValueError("Unknown local experiment")
            header = self.decrypt(row[0], namespace)
            events = [
                self.decrypt(payload, f"{namespace}:{seq}")
                for seq, payload in db.execute(
                    "SELECT sequence,payload FROM events WHERE account=? ORDER BY sequence",
                    (namespace,),
                )
            ]
        return dict(version=1, header=header, events=events)

    def load(self, namespace: str) -> DesktopPaperEngine:
        value = self.export_plain(namespace)
        return self.reconstruct(value)

    def reconstruct(self, value: dict[str, Any]) -> DesktopPaperEngine:
        from uuid import UUID

        header = value["header"]
        engine = DesktopPaperEngine(
            UUID(header["account_id"]),
            PaperConfig.model_validate(header["config"]),
            instant(header["created"]),
            header["bootstrap"],
        )
        head = hashlib.sha256(canonical(header)).hexdigest()
        if value["version"] != 1 or len(value["events"]) > 10000:
            raise ValueError("Invalid journal format")
        for entry in value["events"]:
            if (
                entry["previous"] != head
                or entry["hash"]
                != hashlib.sha256(canonical(entry["record"]) + head.encode()).hexdigest()
            ):
                raise ValueError("Journal integrity mismatch")
            engine.apply_record(entry["record"])
            head = entry["hash"]
        return engine

    def append(self, namespace: str, record: dict[str, Any]) -> None:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            count = db.execute(
                "SELECT count(*) FROM events WHERE account=?", (namespace,)
            ).fetchone()[0]
            if count >= 10000:
                raise ValueError("Journal limit reached; export and retain history")
            if count:
                last = db.execute(
                    "SELECT payload FROM events WHERE account=? AND sequence=?", (namespace, count)
                ).fetchone()[0]
                head = self.decrypt(last, f"{namespace}:{count}")["hash"]
            else:
                header = self.decrypt(
                    db.execute("SELECT payload FROM accounts WHERE id=?", (namespace,)).fetchone()[
                        0
                    ],
                    namespace,
                )
                head = hashlib.sha256(canonical(header)).hexdigest()
            entry = dict(
                record=record,
                previous=head,
                hash=hashlib.sha256(canonical(record) + head.encode()).hexdigest(),
            )
            db.execute(
                "INSERT INTO events VALUES (?,?,?)",
                (namespace, count + 1, self.encrypt(entry, f"{namespace}:{count + 1}")),
            )

    def accounts(self) -> list[tuple[str, str]]:
        result = []
        with self.connect() as db:
            for namespace, payload in db.execute("SELECT id,payload FROM accounts ORDER BY rowid"):
                try:
                    header = self.decrypt(payload, namespace)
                    result.append(
                        (namespace, f"{header['config']['market']['symbol']} · {namespace[:8]}")
                    )
                except Exception:
                    result.append((namespace, f"Locked / unavailable · {namespace[:8]}"))
        return result

    def backup(self, namespace: str, password: str) -> bytes:
        self.load(namespace)
        if not 12 <= len(password) <= 256:
            raise ValueError("Use a password of 12–256 characters")
        salt, nonce = os.urandom(16), os.urandom(12)
        key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000, 32)
        payload = canonical(self.export_plain(namespace))
        if len(payload) > 64 * 1024 * 1024:
            raise ValueError("Backup budget exceeded")
        return b"PAD1" + salt + nonce + AESGCM(key).encrypt(nonce, payload, b"PAD1" + salt)

    def restore(self, blob: bytes, password: str) -> str:
        if not 48 <= len(blob) <= 64 * 1024 * 1024 + 48 or blob[:4] != b"PAD1":
            raise ValueError("Invalid desktop backup")
        if not 12 <= len(password) <= 256:
            raise ValueError("Invalid password length")
        key = hashlib.pbkdf2_hmac("sha256", password.encode(), blob[4:20], 600000, 32)
        value = json.loads(AESGCM(key).decrypt(blob[20:32], blob[32:], blob[:20]))
        self.reconstruct(value)
        namespace = str(uuid4())
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT count(*) FROM accounts").fetchone()[0] >= 100:
                raise ValueError("Account limit reached")
            db.execute(
                "INSERT INTO accounts VALUES (?,?)",
                (namespace, self.encrypt(value["header"], namespace)),
            )
            for index, entry in enumerate(value["events"], 1):
                db.execute(
                    "INSERT INTO events VALUES (?,?,?)",
                    (namespace, index, self.encrypt(entry, f"{namespace}:{index}")),
                )
        return namespace
