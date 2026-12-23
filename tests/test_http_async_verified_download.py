import asyncio
import hashlib
import httpx
import pytest

from pyweb.http_client_origin_policy import OriginPolicy
from pyweb.http_async_verified_download import (
    async_download_verified, async_download_report, async_download_to_disk,
    async_download_authorized, staging_limits,
)

URL = "https://example.test/file"
POLICY = OriginPolicy(["https://example.test"])
DATA = b"hello"
DIGEST = hashlib.sha256(DATA).hexdigest()


def run(fn=async_download_verified, *, handler=None, url=URL, **options):
    async def execute():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
            handler or (lambda request: httpx.Response(200, content=DATA)))) as client:
            return await fn(client, POLICY, url, **options)
    return asyncio.run(execute())


class Disk:
    def __init__(self):
        self.writes = []

    def put_stream(self, name, chunks, **options):
        self.writes.append((name, b"".join(chunks), options))
        return len(self.writes[-1][1])


def test_verified_bytes():
    assert run(expected=DIGEST) == DATA


def test_digest_mismatch():
    with pytest.raises(ValueError, match="digest"):
        run(expected="0"*64)


def test_origin_denied_before_transport():
    with pytest.raises(PermissionError):
        run(url="https://other.test/file", expected=DIGEST,
            handler=lambda _: pytest.fail("unexpected request"))


def test_redirect_not_followed():
    with pytest.raises(ValueError, match="complete"):
        run(expected=DIGEST, handler=lambda _: httpx.Response(302, headers={"Location": URL}))


def test_byte_limit():
    with pytest.raises(ValueError, match="budget"):
        run(expected=DIGEST, maximum=4)


def test_identity_encoding_required():
    with pytest.raises(ValueError, match="encoded"):
        run(expected=DIGEST, handler=lambda _: httpx.Response(
            200, headers={"Content-Encoding": "br"}, stream=httpx.ByteStream(DATA)))


def test_report():
    assert run(async_download_report, expected=DIGEST) == {"bytes": 5, "sha256": DIGEST}


def test_atomic_disk_adapter_only_after_verification():
    disk = Disk()
    with pytest.raises(ValueError):
        run(async_download_to_disk, disk=disk, name="file", expected="0"*64)
    assert not disk.writes
    assert run(async_download_to_disk, disk=disk, name="file", expected=DIGEST) == 5
    assert disk.writes == [("file", DATA, {"max_bytes": 10485760, "overwrite": False})]


def test_authorization_before_request():
    async def deny(*args):
        return False
    with pytest.raises(PermissionError):
        run(async_download_authorized, disk=Disk(), name="file", actor=1, authorize=deny,
            expected=DIGEST, handler=lambda _: pytest.fail("unexpected request"))


def test_staging_budget():
    with pytest.raises(ValueError):
        staging_limits(64*1024*1024+1)
