"""Tests for SSRF defenses, URL canonicalization, RSS/API adapters, and deduplication."""

import socket

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.integrations.news.normalizer import (
    canonicalize_url,
    compute_content_hash,
    strip_html_tags,
)
from app.integrations.news.security import (
    FetchLimitError,
    SafeHttpFetcher,
    UnsafeURLError,
    validate_public_url,
)
from app.models.news import NewsSource
from app.services.ingestion_service import NewsIngestionService


def _public_dns_resolver(
    _host: str,
    _port: int,
    type: int = socket.SOCK_STREAM,  # noqa: A002
) -> list[object]:
    return [(socket.AF_INET, type, 6, "", ("93.184.216.34", 443))]


def _private_dns_resolver(
    _host: str,
    _port: int,
    type: int = socket.SOCK_STREAM,  # noqa: A002
) -> list[object]:
    return [(socket.AF_INET, type, 6, "", ("10.0.0.12", 443))]


@pytest.mark.parametrize(
    "bad_url",
    [
        "ftp://example.org/feed.xml",
        "http://127.0.0.1/admin",
        "http://localhost:8000/health",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/secret",
        "https://user:pass@example.org/feed.xml",
        "https://metadata.google.internal/computeMetadata/v1/",
    ],
)
def test_validate_public_url_blocks_unsafe_targets(bad_url: str) -> None:
    with pytest.raises(UnsafeURLError):
        validate_public_url(bad_url, resolver=_public_dns_resolver)


def test_validate_public_url_blocks_private_dns_resolution_and_disallowed_domain() -> None:
    with pytest.raises(UnsafeURLError):
        validate_public_url("https://rebind.example.org/rss.xml", resolver=_private_dns_resolver)

    with pytest.raises(UnsafeURLError):
        validate_public_url(
            "https://untrusted.example.net/rss.xml",
            allowed_domains=["example.org"],
            resolver=_public_dns_resolver,
        )


def test_fetcher_blocks_ssrf_redirect_and_oversized_response() -> None:
    def redirect_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "example.org":
            return httpx.Response(
                302,
                headers={"location": "http://169.254.169.254/latest/meta-data/"},
            )
        return httpx.Response(200, text="should never reach")

    client = httpx.Client(transport=httpx.MockTransport(redirect_handler))
    fetcher = SafeHttpFetcher(client=client, resolver=_public_dns_resolver)
    with pytest.raises(UnsafeURLError):
        fetcher.fetch_bytes("https://example.org/feed.xml", allowed_domains=["example.org"])

    def large_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "application/xml"},
            content=b"x" * 2048,
        )

    small_limit_client = httpx.Client(transport=httpx.MockTransport(large_handler))
    small_fetcher = SafeHttpFetcher(
        client=small_limit_client,
        max_bytes=512,
        resolver=_public_dns_resolver,
    )
    with pytest.raises(FetchLimitError):
        small_fetcher.fetch_bytes("https://example.org/feed.xml", allowed_domains=["example.org"])


def test_admin_api_rejects_private_ip_source_url(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    resp = client.post(
        "/api/v1/admin/sources",
        headers=admin_headers,
        json={
            "name": "Local Metadata",
            "feed_url": "http://169.254.169.254/latest/meta-data/",
            "source_type": "rss",
        },
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "unsafe_source_url"


def test_url_canonicalization_html_strip_and_rss_deduplication(db_session: Session) -> None:
    assert (
        canonicalize_url("HTTPS://Example.ORG/news/story/?utm_source=x&b=2&a=1#frag")
        == "https://example.org/news/story?a=1&b=2"
    )
    assert strip_html_tags("<p>Hello &amp; <b>world</b>!</p>") == "Hello & world!"
    assert compute_content_hash("Title ", " Summary") == compute_content_hash("title", "summary")

    rss_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <title>Example News</title>
        <item>
          <title>Clean Tech Advances</title>
          <link>https://example.org/articles/clean-tech?utm_source=rss</link>
          <description><![CDATA[<p>Battery costs fell sharply this decade.</p>]]></description>
          <author>J. Doe</author>
        </item>
        <item>
          <title>Clean Tech Advances</title>
          <link>https://example.org/articles/clean-tech?utm_source=mirror</link>
          <description>Battery costs fell sharply this decade.</description>
        </item>
        <item>
          <title>Disallowed External Link</title>
          <link>https://other-domain.com/articles/skip-me</link>
          <description>Should be filtered by allowed_domains.</description>
        </item>
      </channel>
    </rss>"""

    transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            headers={"content-type": "application/rss+xml"},
            content=rss_xml,
        )
    )
    fetcher = SafeHttpFetcher(
        client=httpx.Client(transport=transport),
        resolver=_public_dns_resolver,
    )

    source = NewsSource(
        name="Example RSS",
        feed_url="https://example.org/rss.xml",
        source_type="rss",
        allowed_domains=["example.org"],
        attribution_text="Example News",
        enabled=True,
    )
    db_session.add(source)
    db_session.commit()

    service = NewsIngestionService(db_session, fetcher=fetcher)
    first_job = service.ingest_source(source.id)
    assert first_job.status == "completed"
    assert first_job.items_fetched == 2
    assert first_job.items_inserted == 1
    assert first_job.items_skipped_duplicate == 1

    # Second run skips already stored article
    second_job = service.ingest_source(source.id)
    assert second_job.status == "completed"
    assert second_job.items_inserted == 0
    assert second_job.items_skipped_duplicate == 2
