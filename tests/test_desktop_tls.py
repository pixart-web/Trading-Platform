"""Offline CA-store qualification; never contact a broker or replace certificate checks."""

import os
import ssl
import sys
from pathlib import Path

import certifi
import pytest

from pocket_alpha.desktop.tls import configure_bundled_tls


def test_source_host_keeps_system_tls_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(sys, "frozen", raising=False)
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    assert configure_bundled_tls() == "system"
    assert "SSL_CERT_FILE" not in os.environ


def test_frozen_host_verifies_https_without_build_machine_ca_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    monkeypatch.setenv("SSL_CERT_DIR", str(tmp_path / "absent-system-certs"))
    assert configure_bundled_tls() == "bundled-certifi"
    assert os.environ["SSL_CERT_FILE"] == certifi.where()
    context = ssl.create_default_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    assert len(context.get_ca_certs()) > 0


def test_explicit_operator_ca_store_is_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("SSL_CERT_FILE", certifi.where())
    assert configure_bundled_tls() == "operator-supplied"
    assert os.environ["SSL_CERT_FILE"] == certifi.where()
