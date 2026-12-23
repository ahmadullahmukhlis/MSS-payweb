from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
import pytest
from pyweb.http_basic_auth_admission import BasicAdmission
from pyweb.http_basic_challenge import basic_credentials_header


class Limiter:
    def __init__(self, result=True):
        self.result = result
        self.calls = []

    async def allow(self, key):
        self.calls.append(key)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def setup(*, scheme="https", limiter=None, verify=None, identity=None, authorize=None):
    limiter = limiter if limiter is not None else Limiter()
    app = FastAPI()
    admission = BasicAdmission(verify if verify is not None else lambda u,p: (u,p)==("alice","secret"),
        realm="staff", limiter=limiter, identity=identity or (lambda req: "trusted-client"),
        authorize=authorize, retry_after=9)
    @app.get("/")
    async def root(user=Depends(admission.dependency())):
        return {"user": user}
    return TestClient(app, base_url=scheme+"://example.test"), limiter


def credentials(password="secret"):
    return {"Authorization": basic_credentials_header("alice", password)}


def test_https_admission():
    c, limiter = setup()
    assert c.get("/", headers=credentials()).json() == {"user":"alice"}
    assert len(limiter.calls) == 1 and "trusted-client" not in limiter.calls[0]


def test_plain_http_rejected_before_throttle():
    c, limiter = setup(scheme="http")
    assert c.get("/", headers=credentials()).status_code == 400
    assert not limiter.calls


def test_missing_credentials_throttled_and_challenged():
    c, limiter = setup()
    result = c.get("/")
    assert result.status_code == 401 and result.headers["www-authenticate"].startswith("Basic ")
    assert len(limiter.calls) == 1


def test_duplicate_credentials_rejected():
    c, _ = setup()
    header = credentials()["Authorization"]
    assert c.get("/", headers=[("Authorization",header),("Authorization",header)]).status_code == 401


def test_wrong_password_private_response():
    c, _ = setup()
    result = c.get("/", headers=credentials("bad"))
    assert result.status_code == 401 and result.headers["cache-control"] == "no-store"


def test_limiter_denial_before_verifier():
    c, _ = setup(limiter=Limiter(False), verify=lambda *_: pytest.fail("unexpected verification"))
    result = c.get("/", headers=credentials())
    assert result.status_code == 429 and result.headers["retry-after"] == "9"


def test_async_verifier_and_policy():
    async def verify(u,p):
        return True
    async def authorize(u):
        return False
    c, _ = setup(verify=verify, authorize=authorize)
    assert c.get("/", headers=credentials()).status_code == 403


def test_backend_failures_private():
    for limiter in (Limiter(1), Limiter(RuntimeError("private details"))):
        c, _ = setup(limiter=limiter)
        result = c.get("/", headers=credentials())
        assert result.status_code == 503 and "private details" not in result.text


def test_invalid_identity_preflight():
    c, limiter = setup(identity=lambda req: "")
    assert c.get("/", headers=credentials()).status_code == 400
    assert not limiter.calls


def test_non_boolean_verification():
    c, _ = setup(verify=lambda *_: 1)
    assert c.get("/", headers=credentials()).status_code == 503
