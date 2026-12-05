"""Frozen desktop HTTPS uses its bundled trust roots, never a build-machine CA path."""

import os
import ssl
import sys
from pathlib import Path


def configure_bundled_tls() -> str:
    if not getattr(sys, "frozen", False):
        return "system"
    import certifi

    bundle = Path(certifi.where())
    if not bundle.is_file():
        raise RuntimeError("Bundled HTTPS trust store is missing; public data access is blocked")
    supplied = bool(os.environ.get("SSL_CERT_FILE"))
    os.environ.setdefault("SSL_CERT_FILE", str(bundle))
    context = ssl.create_default_context()
    if (
        context.verify_mode != ssl.CERT_REQUIRED
        or not context.check_hostname
        or not context.get_ca_certs()
    ):
        raise RuntimeError("A verified HTTPS trust store is required")
    return "operator-supplied" if supplied else "bundled-certifi"
