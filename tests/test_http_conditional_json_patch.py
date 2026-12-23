from threading import RLock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.filesystem import Storage
from pyweb.storage_atomic_json_document import JsonDocuments
from pyweb.http_conditional_json_patch import ConditionalJsonPatch


def setup(tmp_path):
    docs=JsonDocuments(Storage(tmp_path),max_bytes=1024)
    docs.put("profile.json",{"name":"Old","secret":"hidden"})
    service=ConditionalJsonPatch(docs,lock=RLock(),readable=["/name"],writable=["/name"])
    app=FastAPI()
    def current_user():
        return "operator"
    def object_policy(actor,name):
        return actor=="operator" and name=="profile.json"
    endpoint=service.endpoint(current_user,lambda r,a:r.path_params["name"],object_policy,
                              lambda a,n,m,p:p=="/name")
    app.add_api_route("/{name}",endpoint,methods=["PATCH"])
    return docs,service,TestClient(app)


def headers(tag):
    return {"content-type":"application/json-patch+json","if-match":tag}


def test_patch_and_conflict(tmp_path):
    docs,service,client=setup(tmp_path)
    tag=service.etag(docs.get("profile.json"))
    operations=[{"op":"replace","path":"/name","value":"New"}]
    response=client.patch("/profile.json",json=operations,headers=headers(tag))
    assert response.status_code==204 and response.content==b""
    assert response.headers["etag"]==service.etag(docs.get("profile.json"))
    assert response.headers["cache-control"]=="private, no-store"
    assert client.patch("/profile.json",json=operations,headers=headers(tag)).status_code==412
    assert docs.get("profile.json")=={"name":"New","secret":"hidden"}


def test_policy_and_failed_test_rollback(tmp_path):
    docs,service,client=setup(tmp_path)
    tag=service.etag(docs.get("profile.json"))
    assert client.patch("/profile.json",json=[{"op":"copy","from":"/secret","path":"/name"}],
                        headers=headers(tag)).status_code==404
    operations=[{"op":"replace","path":"/name","value":"New"},
                {"op":"test","path":"/name","value":"wrong"}]
    assert client.patch("/profile.json",json=operations,headers=headers(tag)).status_code==422
    assert docs.get("profile.json")["name"]=="Old"


def test_admission(tmp_path):
    docs,service,client=setup(tmp_path)
    tag=service.etag(docs.get("profile.json"))
    assert client.patch("/missing.json",content="invalid",headers=headers(tag)).status_code==404
    assert client.patch("/profile.json",json=[]).status_code==415
    assert client.patch("/profile.json",content="[]",headers={"content-type":"application/json-patch+json"}).status_code==428
    assert client.patch("/profile.json",json=[],headers=headers("*")).status_code==412
    assert client.patch("/profile.json",content="x"*1025,headers=headers(tag)).status_code==413
    assert client.patch("/profile.json",content='[{"op":"test","op":"replace","path":"/name","value":"x"}]',
                        headers=headers(tag)).status_code==400
