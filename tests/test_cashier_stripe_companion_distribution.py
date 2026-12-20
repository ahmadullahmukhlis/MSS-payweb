import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/cashier-stripe/src"))
    return importlib.import_module("mss_pyweb_cashier_stripe")
@pytest.fixture
def setup(pkg,monkeypatch):
    created=[]
    class Fake:
        def __init__(self,*args,**kw):self.args=args;self.kw=kw;self.closed=False;created.append(self)
        def close(self):self.closed=True
    monkeypatch.setattr(pkg.StripeServices,"_types",{"billing":Fake,"intents":Fake})
    scope=pkg.StripeServices("sk_test_fake",lambda *a:True,success_url="https://example.org/ok",cancel_url="https://example.org/cancel")
    return scope,created
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
def test_lazy(setup):assert setup[1]==[]
def test_cache(setup):
    s,created=setup
    assert s.service("billing") is s.service("billing") and len(created)==1
def test_options(setup):assert setup[0].service("intents",currencies=("usd",)).kw["currencies"]==("usd",)
def test_policy(setup):assert callable(setup[0].service("billing").args[1])
def test_close(setup):
    s,_=setup
    with s:client=s.service("billing")
    assert client.closed
def test_closed(setup):
    s,_=setup;s.close()
    with pytest.raises(RuntimeError):s.service("billing")
def test_unknown(setup):
    with pytest.raises(ValueError):setup[0].service("unknown")
def test_override(setup):
    with pytest.raises(ValueError):setup[0].service("billing",api_version="other")
def test_reconfigure(setup):
    s,_=setup;s.service("intents")
    with pytest.raises(ValueError):s.service("intents",currencies=("eur",))
