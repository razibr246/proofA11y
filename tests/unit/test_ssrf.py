import pytest

from apps.worker.ssrf_guard import SSRFBlockedError, is_public_ip, validate_url


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://169.254.169.254/latest/meta-data/",
        "http://127.0.0.1:8000/api/v1/scans",
        "http://localhost:5432/",
        "http://10.0.0.1/admin",
        "http://172.16.0.5/",
        "http://192.168.1.1/router",
        "http://[::1]/",
        "http://0.0.0.0/",
        "file:///etc/passwd",
        "ftp://example.com/resource",
        "http://user:pass@example.com/",
        "http://metadata.google.internal/computeMetadata/v1/",
    ],
)
def test_ssrf_blocks_internal_and_unsafe_urls(bad_url: str) -> None:
    with pytest.raises(SSRFBlockedError):
        validate_url(bad_url, allow_local_demo=True, resolve_dns=False)


def test_ssrf_allows_scoped_demo_target() -> None:
    url = "http://127.0.0.1:8000/demo-targets/bakery/index.html"
    assert validate_url(url, allow_local_demo=True, resolve_dns=False) == url


def test_is_public_ip() -> None:
    assert is_public_ip("93.184.216.34") is True
    assert is_public_ip("10.0.0.1") is False
    assert is_public_ip("169.254.169.254") is False
    assert is_public_ip("127.0.0.1") is False
    assert is_public_ip("::1") is False
