from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.storage_signed_download_api import signed_download_router
from test_storage_signed_download import setup,allow

def test_signed_download_issuance_router(tmp_path):
    disk,service=setup(tmp_path)
    def current(x_actor:str=Header("operator")):return x_actor
    app=FastAPI()
    app.include_router(signed_download_router(service,current,lambda actor:actor,allow))
    c=TestClient(app)
    endpoint=service.path+"/issue"
    payload={"object":"orders/report.txt","filename":"report.txt","ttl":30}
    result=c.post(endpoint,json=payload)
    assert result.status_code==201 and result.headers["cache-control"]=="private, no-store"
    assert result.headers["referrer-policy"]=="no-referrer"
    url=result.json()["url"]
    assert result.json()["expires_in"]==30
    assert c.get(url).content==b"private"
    assert c.get(url.replace("/downloads","/%64ownloads")).status_code==404
    assert c.get(url,headers={"X-Actor":"visitor"}).status_code==404
    assert c.post(endpoint,json=payload,headers={"X-Actor":"visitor"}).status_code==404
    assert c.post(endpoint,json={**payload,"ttl":True}).status_code==422
    assert c.post(endpoint,json={**payload,"ttl":service.signer.max_ttl+1}).status_code==422
    assert c.post(endpoint,json={**payload,"subject":"operator"}).status_code==422
    disk.put("orders/report.txt",b"changed")
    assert c.get(url).status_code==404
