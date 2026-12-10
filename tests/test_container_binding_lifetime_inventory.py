from pyweb.container import Container
from pyweb.container_binding_lifetime_inventory import binding_inventory
def test_inventory():
    c=Container()
    c.bind("service",lambda c:object(),singleton=True)
    c.bind("request",lambda c:object(),scoped=True)
    c.instance("explicit",object())
    rows={r["key"]:r for r in binding_inventory(c)}
    assert rows["service"]["lifetime"]=="singleton"
    assert not rows["service"]["initialized"]
    c.resolve("service")
    assert next(r for r in binding_inventory(c) if r["key"]=="service")["initialized"]
