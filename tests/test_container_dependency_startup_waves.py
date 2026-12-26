import pytest
from graphlib import CycleError
from pyweb.container import Container
from pyweb.container_binding_lifetime_inventory import binding_startup_waves,binding_impact_plan

def test_waves_and_impact():
    c=Container()
    for key in ("db","cache","repo","app","unrelated"):
        c.bind(key,lambda container:None)
    graph={"db":[],"cache":[],"repo":["db"],"app":["repo","cache"]}
    assert binding_startup_waves(c,graph)==(("db","cache"),("repo",),("app",))
    report=binding_impact_plan(c,graph,["db"])
    assert report["startup"]==("db","repo","app")
    assert report["shutdown"]==("app","repo","db")
    assert binding_impact_plan(c,graph,["unrelated"])["startup"]==("unrelated",)
    with pytest.raises(CycleError):binding_startup_waves(c,{"db":["repo"],"repo":["db"]})
