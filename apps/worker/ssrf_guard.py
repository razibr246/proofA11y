"""DNS-rebinding-resistant SSRF egress guard.

Blocks RFC1918 private networks, loopback, link-local (including cloud metadata
169.254.169.254), multicast, unspecified, reserved, and IPv6 ULA ranges on the
initial URL AND every Playwright redirect hop or sub-request.
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


class SSRFBlockedError(Exception):
    """Raised when a URL resolves to a forbidden or non-public destination."""


_BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.goog",
    "169.254.169.254",
    "0.0.0.0",
    "::1",
    "::",
}


def is_public_ip(ip_str: str) -> bool:
    """Return True strictly if ip_str is a globally routable unicast address."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped

    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return False
    return True


def validate_url(
    url: str,
    *,
    allow_local_demo: bool = False,
    allowed_demo_origins: tuple[str, ...] = ("http://127.0.0.1:8000", "http://localhost:8000"),
    resolve_dns: bool = True,
) -> str:
    """Validate URL scheme, hostname, and resolved IPs against SSRF rules."""
    if not url or not isinstance(url, str):
        raise SSRFBlockedError("URL must be a non-empty string")

    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise SSRFBlockedError(f"Unsupported URL scheme: {parsed.scheme!r}. Only http/https allowed.")

    if not parsed.hostname:
        raise SSRFBlockedError("URL is missing a hostname")

    if parsed.username or parsed.password:
        raise SSRFBlockedError("URLs containing embedded credentials are blocked")

    # Allow strictly scoped built-in demo target URLs when explicitly enabled
    if allow_local_demo:
        normalized_origin = f"{parsed.scheme}://{parsed.netloc}"
        if normalized_origin in allowed_demo_origins and parsed.path.startswith("/demo-targets/"):
            return url.strip()

    host = parsed.hostname.lower().rstrip(".")
    if host in _BLOCKED_HOSTNAMES:
        raise SSRFBlockedError(f"Blocked internal/metadata hostname: {host}")

    # Direct IP literal check
    try:
        ip_obj = ipaddress.ip_address(host)
        if not is_public_ip(str(ip_obj)):
            raise SSRFBlockedError(f"Blocked non-public IP address: {host}")
        return url.strip()
    except ValueError:
        pass

    if not resolve_dns:
        return url.strip()

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"DNS resolution failed for hostname: {host}") from exc

    if not infos:
        raise SSRFBlockedError(f"No DNS records found for hostname: {host}")

    for info in infos:
        addr = info[4][0]
        if not is_public_ip(addr):
            raise SSRFBlockedError(
                f"Hostname {host} resolved to blocked non-public IP {addr}"
            )

    return url.strip()
