from pyweb.container import Container

def test_binding_inspection_and_eviction():
    c=Container()
    assert not c.bound("service")
    c.bind("service",lambda _:object(),singleton=True)
    first=c.resolve("service")
    assert c.bound("service")
    assert c.forget_instance("service")
    assert c.resolve("service") is not first
    assert not c.forget_instance("missing")
    c.instance("value",None)
    assert c.bound("value")
    assert c.forget_instance("value")
    assert not c.bound("value")
