"""Shared HTTPS defaults for outbound provider requests."""

import ssl

import truststore


def system_ssl_context() -> ssl.SSLContext:
    """Use the operating system trust store while keeping certificate checks enabled."""
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
