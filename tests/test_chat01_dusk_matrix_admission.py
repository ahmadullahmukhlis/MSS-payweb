import pytest
from pyweb.dusk_sessions import browser_engines, scenario_names, run_user_scenarios, run_matrix

def test_invalid_engine():
    with pytest.raises(ValueError):
        browser_engines([[]])

@pytest.mark.parametrize("name", [" ", "x"*121, "bad\nname"])
def test_invalid_name(name):
    with pytest.raises(ValueError):
        scenario_names({name:lambda b: True})

def test_duplicate_users():
    browser=object()
    with pytest.raises(ValueError):
        run_user_scenarios([browser,browser],lambda b: True)

def test_registry_snapshot(monkeypatch):
    from contextlib import contextmanager
    import pyweb.dusk_sessions as module
    @contextmanager
    def sessions(*args,**kwargs):
        yield (object(),)
    monkeypatch.setattr(module,"sessions",sessions)
    scenarios={}
    def first(browser):
        scenarios["second"]=lambda b: False
        return True
    scenarios.update(first=first,second=lambda b: True)
    assert run_matrix("http://localhost",["chromium"],scenarios)=={("chromium","first"):True,("chromium","second"):True}
