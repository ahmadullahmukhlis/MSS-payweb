
import pytest
from pyweb.health_registry import HealthChecks

def test_health_composition():
    h=HealthChecks().register_specs({"db":(lambda:True,True),"disk":(lambda:False,True)})
    h.register_optional("cache",lambda:False)
    assert h.missing_names(["db","missing"])==("missing",)
    assert h.require_names(["db"])==("db",)
    assert h.names_under("d")==("db","disk")
    assert h.ready_for(["db","cache"])
    assert not h.all_healthy()
    assert h.passing_names()==("db",)
    assert h.critical_failures()==("disk",)
    clone=h.clone()
    clone.forget("disk")
    assert clone.ready() and not h.ready()
    with pytest.raises(LookupError):
        h.require_names(["missing"])
    with pytest.raises(ValueError):
        h.register_specs({"db":(lambda:True,False),"new":(lambda:True,True)})
    assert not h.has("new")
