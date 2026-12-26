import pytest
from fastapi import FastAPI
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.distributed import RateWindow,SharedRateLimiter
from pyweb.shared_admission import AdmissionSettings,install_shared_admission

def test_environment_validation():
    settings=AdmissionSettings.from_env({"PYWEB_SHARED_RATE_LIMIT":"true","PYWEB_AUTH_IP_LIMIT":"2","PYWEB_RATE_LIMIT_NAMESPACE":"service"})
    assert settings.enabled and settings.auth_ip==2 and settings.namespace=="service"
    for env in ({"PYWEB_SHARED_RATE_LIMIT":"yes"},{"PYWEB_AUTH_ACCOUNT_LIMIT":"0"},{"PYWEB_RATE_LIMIT_SECONDS":"-1"},{"PYWEB_RATE_LIMIT_NAMESPACE":"bad space"}):
        with pytest.raises(ValueError):AdmissionSettings.from_env(env)

def test_cross_worker_budgets_and_isolation():
    db=Database("sqlite://")
    RateWindow.__table__.create(db.engine)
    a=Auth(db);b=Auth(db)
    s=AdmissionSettings(enabled=True,auth_ip=1,auth_account=1,fortify_ip=1,fortify_account=1)
    first=FastAPI();second=FastAPI()
    install_shared_admission(first,a,settings=s,recent_key=b"k"*32)
    install_shared_admission(second,b,settings=s,recent_key=b"k"*32)
    assert a.limiter.allow("key")
    assert not b.limiter.allow("key")
    assert a.account_limiter.allow("key")
    assert not b.account_limiter.allow("key")
    assert first.state.mss_admission_backends["fortify-ip"].allow("key")
    assert not second.state.mss_admission_backends["fortify-ip"].allow("key")
    assert first.state.mss_admission_backends["fortify-account"].allow("key")
    assert 1<=a.limiter.retry_after("key")<=60
    with pytest.raises(ValueError):install_shared_admission(first,a,settings=s)
    db.dispose()

def test_disabled_keeps_local_backends():
    db=Database("sqlite://")
    auth=Auth(db);original=auth.limiter;app=FastAPI()
    assert install_shared_admission(app,auth,settings=AdmissionSettings(),recent_key=b"k"*32)
    assert auth.limiter is original
    assert not hasattr(app.state,"mss_admission_backends")
    db.dispose()
