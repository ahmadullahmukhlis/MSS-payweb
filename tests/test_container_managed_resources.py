from contextlib import contextmanager
from pyweb.container import Container
from pyweb.container_managed_resources import managed_scope

def test_cleanup():
    events=[]
    @contextmanager
    def resource():
        events.append("open")
        try:yield 42
        finally:events.append("close")
    c=Container()
    c.bind("resource",lambda _:resource())
    with managed_scope(c,["resource"]) as values:
        assert values["resource"]==42
    assert events==["open","close"]
