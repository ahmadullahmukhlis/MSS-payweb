import pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.security_authorization_regression_matrix import assert_access_matrix
def test_matrix():
    app=FastAPI()
    @app.get("/private")
    def denied():raise HTTPException(403)
    c=TestClient(app)
    assert assert_access_matrix(c,[{"method":"GET","path":"/private","status":403}])==[403]
    with pytest.raises(AssertionError):assert_access_matrix(c,[{"method":"GET","path":"/private","status":200}])
