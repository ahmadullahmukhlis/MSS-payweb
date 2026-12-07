import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.broadcast_sse_stream import sse_router

def test_stream():
    class Bus:
        def poll(self,channel,after,limit):
            assert after==3
            return [{"id":4,"payload":{"message":"ok"}}]
    app=FastAPI()
    app.include_router(sse_router(Bus(),lambda:1,lambda user,channel:channel=="public",interval=.1,max_polls=1))
    client=TestClient(app)
    assert client.get("/broadcast-stream/private").status_code==403
    assert client.get("/broadcast-stream/public",headers={"last-event-id":"bad"}).status_code==400
    response=client.get("/broadcast-stream/public",headers={"last-event-id":"3"})
    assert response.status_code==200
    assert 'id: 4' in response.text

def test_configuration():
    with pytest.raises(ValueError): sse_router(None,None,None,interval=0)
