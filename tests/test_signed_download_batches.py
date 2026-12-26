import pytest
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.storage_signed_download_api import signed_download_router
from test_storage_signed_download import setup

def test_download_batch(tmp_path):
    disk,service=setup(tmp_path)
    disk.put("orders/second.txt",b"next")
    def current(x_actor:str=Header("operator")):return x_actor
    def allow(actor,name):return actor=="operator" and name.startswith("orders/")
    app=FastAPI();app.include_router(signed_download_router(service,current,lambda actor:actor,allow,max_batch_bytes=11))
    c=TestClient(app);p=service.path+"/issue/batch"
    entries=[{"object":"orders/report.txt"},{"object":"orders/second.txt","filename":"second.txt"}]
    result=c.post(p,json={"entries":entries,"ttl":30})
    assert result.status_code==201,result.text
    assert result.json()["total_bytes"]==11
    assert result.headers["referrer-policy"]=="no-referrer"
    assert [c.get(row["url"]).content for row in result.json()["data"]]==[b"private",b"next"]
    assert c.post(p,json={"entries":[entries[0],entries[0]]}).status_code==422
    assert c.post(p,json={"entries":entries,"ttl":True}).status_code==422
    assert c.post(p,json={"entries":entries},headers={"X-Actor":"other"}).status_code==404
    assert c.post(p,json={"entries":[entries[0],{"object":"private/secret"}]}).status_code==404
    disk.put("orders/second.txt",b"too long")
    assert c.post(p,json={"entries":entries}).status_code==404
