import asyncio
import pytest
from pyweb.http_content_disposition import async_download_policy_authorized

def test_authorized_download():
    policy={"txt":"text/plain"}
    async def authorize(actor,filename,media):
        return actor=="owner" and filename=="report.txt" and media=="text/plain"
    response=asyncio.run(async_download_policy_authorized(b"hello","report.txt",policy,actor="owner",authorize=authorize))
    assert response.body==b"hello"
    assert response.headers["content-disposition"].startswith("attachment;")
    with pytest.raises(PermissionError):
        asyncio.run(async_download_policy_authorized(b"hello","report.txt",policy,actor="guest",authorize=authorize))

def test_sync_policy_is_explicit():
    with pytest.raises(PermissionError):
        asyncio.run(async_download_policy_authorized(b"x","a.txt",{"txt":"text/plain"},actor="owner",authorize=lambda *args:1))
