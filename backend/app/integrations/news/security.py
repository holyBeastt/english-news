"""SSRF protection and bounded safe HTTP fetching for news ingestion."""

import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_CONTENT_TYPES = (
    "application/rss+xml",
    "application/atom+xml",
    "application/xml",
    "text/xml",
    "application/json",
    "text/plain",
    "text/html",
)
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


class UnsafeURLError(ValueError):
    """Raised when a URL violates scheme, domain allowlist, or SSRF IP checks."""


class FetchLimitError(RuntimeError):
    """Raised when an external response exceeds byte limits or fails content validation."""


def _is_public_ip(ip_str: str) -> bool:
    addr = ipaddress.ip_address(ip_str)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return (
        addr.is_global
        and not addr.is_private
        and not addr.is_loopback
        and not addr.is_link_local
        and not addr.is_multicast
        and not addr.is_reserved
        and not addr.is_unspecified
    )


def _domain_matches(hostname: str, allowed_domains: list[str]) -> bool:
    host = hostname.lower().rstrip(".")
    for domain in allowed_domains:
        clean = domain.strip().lower().rstrip(".")
        if not clean:
            continue
        if host == clean or host.endswith(f".{clean}"):
            return True
    return False


def validate_url_syntax(
    url: str,
    allowed_domains: list[str] | None = None,
) -> tuple[str, int]:
    """Validate URL scheme, credentials, host syntax, literal IP, and domain allowlist."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Unsupported URL scheme: {parsed.scheme!r}")
    if parsed.username or parsed.password:
        raise UnsafeURLError("Credentials in URL are not allowed.")
    hostname = parsed.hostname
    if not hostname:
        raise UnsafeURLError("URL must contain a valid hostname.")

    normalized_host = hostname.lower().rstrip(".")
    if normalized_host in BLOCKED_HOSTNAMES or normalized_host.endswith(".internal"):
        raise UnsafeURLError(f"Blocked internal hostname: {hostname}")

    # Reject literal non-global IPs immediately (e.g. 127.0.0.1, 169.254.169.254, ::1).
    try:
        ipaddress.ip_address(normalized_host)
    except ValueError:
        pass
    else:
        if not _is_public_ip(normalized_host):
            raise UnsafeURLError(f"Blocked non-public IP address: {hostname}")

    if allowed_domains and not _domain_matches(normalized_host, allowed_domains):
        raise UnsafeURLError(f"Domain {hostname!r} is not in allowed_domains.")

    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    return normalized_host, port


def validate_public_url(
    url: str,
    allowed_domains: list[str] | None = None,
    resolver: Callable[..., list[object]] | None = None,
) -> str:
    """Validate URL syntax, allowlist, and DNS resolution against private/internal IP ranges."""
    hostname, port = validate_url_syntax(url, allowed_domains=allowed_domains)
    dns_lookup = resolver or socket.getaddrinfo
    try:
        records = dns_lookup(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Could not resolve hostname {hostname!r}: {exc}") from exc

    if not records:
        raise UnsafeURLError(f"No DNS records returned for {hostname!r}")

    for record in records:
        # record is (family, type, proto, canonname, sockaddr)
        sockaddr = record[4]  # type: ignore[index]
        ip_str = str(sockaddr[0]).split("%")[0]
        if not _is_public_ip(ip_str):
            raise UnsafeURLError(f"Resolved non-public IP {ip_str!r} for {hostname!r}")

    return url.strip()


class SafeHttpFetcher:
    """Bounded HTTP client enforcing SSRF validation on initial URLs and redirects."""

    def __init__(
        self,
        *,
        timeout_seconds: int | None = None,
        max_bytes: int | None = None,
        user_agent: str | None = None,
        client: httpx.Client | None = None,
        resolver: Callable[..., list[object]] | None = None,
    ) -> None:
        settings = get_settings()
        self.timeout_seconds = timeout_seconds or settings.crawl_timeout_seconds
        self.max_bytes = max_bytes or settings.crawl_max_bytes
        self.user_agent = user_agent or settings.crawl_user_agent
        self._client = client
        self._resolver = resolver

    def fetch_bytes(
        self,
        url: str,
        *,
        allowed_domains: list[str] | None = None,
        max_redirects: int = 3,
    ) -> tuple[bytes, str]:
        """Fetch URL safely, validating redirects, content-type, and max byte size."""
        current_url = validate_public_url(
            url,
            allowed_domains=allowed_domains,
            resolver=self._resolver,
        )

        own_client = self._client is None
        client = self._client or httpx.Client(
            timeout=self.timeout_seconds,
            follow_redirects=False,
            headers={"User-Agent": self.user_agent},
        )
        try:
            for _ in range(max_redirects + 1):
                with client.stream("GET", current_url) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise FetchLimitError("Redirect response missing Location header.")
                        next_url = urljoin(current_url, location)
                        current_url = validate_public_url(
                            next_url,
                            allowed_domains=allowed_domains,
                            resolver=self._resolver,
                        )
                        continue

                    response.raise_for_status()
                    content_type = response.headers.get("content-type", "").split(";")[0].lower()
                    if content_type and not any(
                        content_type.startswith(allowed) for allowed in ALLOWED_CONTENT_TYPES
                    ):
                        raise FetchLimitError(f"Disallowed content type: {content_type!r}")

                    chunks: list[bytes] = []
                    total = 0
                    for chunk in response.iter_bytes():
                        total += len(chunk)
                        if total > self.max_bytes:
                            raise FetchLimitError(
                                f"Response exceeded maximum allowed size ({self.max_bytes} bytes)."
                            )
                        chunks.append(chunk)
                    return b"".join(chunks), current_url

            raise FetchLimitError(f"Exceeded maximum redirects ({max_redirects}).")
        finally:
            if own_client:
                client.close()
