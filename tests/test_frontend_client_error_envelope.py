from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb.frontend_client_error_envelope import install_validation_envelope
class Input(BaseModel):count:int
def test_envelope():
    app=install_validation_envelope(FastAPI())
    @app.post("/")
    def save(data:Input):return {}
    response=TestClient(app).post("/",json={"count":"private-example"})
    assert response.status_code==422
    assert response.json()["code"]=="validation_failed"
    assert "private-example" not in response.text
