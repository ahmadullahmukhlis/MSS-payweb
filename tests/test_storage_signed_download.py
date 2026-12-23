import pytest
from urllib.parse import urlsplit
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.filesystem import Storage
from pyweb.signed_urls import SignedURLs
from pyweb.storage_signed_download import TemporaryDownloads


def setup(tmp_path):
    disk=Storage(tmp_path)
    disk.put("orders/report.txt",b"private")
    return disk,TemporaryDownloads(disk,SignedURLs(b"x"*32,scope="downloads"))


def allow(actor,name):
    return actor=="operator" and name=="orders/report.txt"


def issue(service):
    return service.issue("orders/report.txt",actor="operator",subject="user-1",authorize=allow)


def redeem(service,url,**kwargs):
    parts=urlsplit(url)
    return service.redeem(parts.path,parts.query,**{
        "actor":"operator","subject":"user-1","authorize":allow,**kwargs})


def test_download_version_and_headers(tmp_path):
    disk,service=setup(tmp_path)
    url=issue(service)
    response=redeem(service,url)
    assert response.body==b"private"
    assert response.headers["cache-control"]=="private, no-store"
    assert response.headers["referrer-policy"]=="no-referrer"
    assert response.headers["content-length"]=="7"
    disk.put("orders/report.txt",b"changed")
    with pytest.raises(ValueError):
        redeem(service,url)


def test_actor_binding_and_policy_recheck(tmp_path):
    _,service=setup(tmp_path)
    url=issue(service)
    with pytest.raises(PermissionError):
        redeem(service,url,subject="user-2")
    with pytest.raises(PermissionError):
        redeem(service,url,authorize=lambda *a:False)
    with pytest.raises(PermissionError):
        redeem(service,url,method="POST")


def test_tampering_and_issue_denied(tmp_path):
    _,service=setup(tmp_path)
    with pytest.raises(PermissionError):
        service.issue("orders/report.txt",actor="visitor",subject="user-1",authorize=allow)
    with pytest.raises(ValueError):
        redeem(service,issue(service)+"&size=8")
    with pytest.raises(ValueError):
        service.issue("../private",actor="operator",subject="user-1",authorize=allow)


def test_budget_and_fastapi(tmp_path):
    disk,service=setup(tmp_path)
    tiny=TemporaryDownloads(disk,service.signer,max_bytes=2)
    with pytest.raises(ValueError):
        issue(tiny)
    app=FastAPI()
    def current_user():
        return "operator"
    app.add_api_route(service.path,service.dependency(current_user,lambda actor:"user-1",allow),
                      methods=["GET"])
    client=TestClient(app)
    url=issue(service)
    assert client.get(url).content==b"private"
    assert client.get(url+"&object=another").status_code==404
    disk.delete("orders/report.txt")
    response=client.get(url)
    assert response.status_code==404 and response.headers["cache-control"]=="private, no-store"
