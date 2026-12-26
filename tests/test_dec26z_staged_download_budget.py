import asyncio
import hashlib
import httpx
import pytest
from pyweb.http_client_origin_policy import OriginPolicy
from pyweb.http_async_staged_download import StagingBudget,staged_download,staged_download_report

URL="https://example.test/file"
POLICY=OriginPolicy(["https://example.test"])
DATA=b"abc"
D=hashlib.sha256(DATA).hexdigest()
def client(handler=None):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler or (lambda r:httpx.Response(200,content=DATA))))
def run(fn):asyncio.run(fn())
def test_byte_budget():
    b=StagingBudget(maximum_bytes=10)
    with b.reserve(6):
        with pytest.raises(OverflowError): 
            with b.reserve(5):pass
        assert b.statistics()["available_bytes"]==4
    assert b.statistics()["reserved_bytes"]==0
def test_count_budget():
    b=StagingBudget(maximum_downloads=1)
    with b.reserve(1):
        with pytest.raises(OverflowError):
            with b.reserve(1):pass
    assert b.statistics()["rejected"]==1
def test_lifetime():
    async def main():
        b=StagingBudget(maximum_bytes=10)
        async with client() as c:
            async with staged_download(c,POLICY,URL,expected=D,maximum=5,budget=b) as (f,r):
                assert f.read()==DATA and b.statistics()["reserved_bytes"]==5
            assert b.statistics()["active"]==0
    run(main)
def test_fail_before_network():
    async def main():
        b=StagingBudget(maximum_bytes=2)
        async with client(lambda r:pytest.fail("network called")) as c:
            with pytest.raises(OverflowError):await staged_download_report(c,POLICY,URL,expected=D,maximum=3,budget=b)
    run(main)
def test_digest_failure_cleanup():
    async def main():
        b=StagingBudget(maximum_bytes=10)
        async with client() as c:
            with pytest.raises(ValueError):await staged_download_report(c,POLICY,URL,expected="0"*64,maximum=5,budget=b)
        assert b.statistics()["active"]==0
    run(main)
def test_cancel_cleanup():
    async def main():
        b=StagingBudget(maximum_bytes=10)
        entered=asyncio.Event()
        async def handler(r):entered.set();await asyncio.sleep(100)
        async with client(handler) as c:
            t=asyncio.create_task(staged_download_report(c,POLICY,URL,expected=D,maximum=5,budget=b))
            await entered.wait();t.cancel()
            with pytest.raises(asyncio.CancelledError):await t
        assert b.statistics()["reserved_bytes"]==0
    run(main)
def test_expected_size():
    async def main():
        async with client() as c:
            assert (await staged_download_report(c,POLICY,URL,expected=D,expected_size=3))["bytes"]==3
            with pytest.raises(ValueError,match="length"):await staged_download_report(c,POLICY,URL,expected=D,expected_size=4)
    run(main)
def test_expected_size_type():
    async def main():
        async with client(lambda r:pytest.fail("network called")) as c:
            with pytest.raises(ValueError):await staged_download_report(c,POLICY,URL,expected=D,expected_size=True)
    run(main)
def test_swallowed_timeout():
    async def main():
        async def handler(r):
            try:await asyncio.sleep(100)
            except asyncio.CancelledError:return httpx.Response(200,content=DATA)
        async with client(handler) as c:
            with pytest.raises(TimeoutError):await staged_download_report(c,POLICY,URL,expected=D,timeout=.01)
    run(main)
def test_invalid_budget():
    with pytest.raises(ValueError):StagingBudget(maximum_bytes=True)
    with pytest.raises(ValueError):StagingBudget(maximum_downloads=0)
