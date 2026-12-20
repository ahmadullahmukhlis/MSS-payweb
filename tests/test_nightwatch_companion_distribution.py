import importlib
from pathlib import Path
import pytest

@pytest.fixture
def setup(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/nightwatch/src"))
    pkg=importlib.import_module("mss_pyweb_nightwatch")
    mod=importlib.import_module("mss_pyweb_nightwatch.monitor")
    report={"sufficient_samples":True,"alerts":[],"samples":20}
    monkeypatch.setattr(mod,"evaluate",lambda *a,**k:dict(report))
    events=[]
    return pkg,report,events,pkg.Monitor(None,notify=events.append)

def test_exports(setup):assert all(hasattr(setup[0],n) for n in setup[0].__all__)
def test_healthy(setup):assert setup[3].poll()["notifications"]==0
def test_trigger(setup):
    _,r,e,m=setup;r["alerts"]=["error-rate"]
    assert m.poll()["notifications"]==1 and e[0]["state"]=="triggered"
def test_dedupe(setup):
    _,r,e,m=setup;r["alerts"]=["slow-rate"];m.poll()
    assert m.poll()["notifications"]==0 and len(e)==1
def test_resolution(setup):
    _,r,e,m=setup;r["alerts"]=["slow-rate"];m.poll();r["alerts"]=[]
    assert m.poll()["notifications"]==1 and e[-1]["state"]=="resolved"
def test_low_samples(setup):
    _,r,e,m=setup;r["alerts"]=["slow-rate"];m.poll();r.update(alerts=[],sufficient_samples=False)
    assert m.poll()["notifications"]==0 and len(e)==1
def test_multiple(setup):
    _,r,e,m=setup;r["alerts"]=["slow-rate","error-rate"]
    assert m.poll()["notifications"]==2 and [x["alert"] for x in e]==["error-rate","slow-rate"]
def test_callback_retry(setup):
    pkg,r,e,_=setup;r["alerts"]=["error-rate"]
    def fail(_):raise RuntimeError("failed")
    m=pkg.Monitor(None,notify=fail)
    with pytest.raises(RuntimeError):m.poll()
    m.notify=e.append
    assert m.poll()["notifications"]==1
def test_reentrant(setup):
    pkg,r,e,_=setup;r["alerts"]=["error-rate"]
    m=pkg.Monitor(None,notify=lambda _:m.poll())
    with pytest.raises(RuntimeError,match="already running"):m.poll()
def test_config(setup):
    with pytest.raises(ValueError):setup[0].Monitor(None,notify=None)
