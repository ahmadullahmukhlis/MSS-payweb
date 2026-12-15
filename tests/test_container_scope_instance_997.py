from pyweb.container import Container

def test_resolved_tracks_context_and_rebinding():
    c=Container()
    c.bind("x",lambda _:object(),scoped=True)
    assert not c.resolved("x")
    with c.scope():
        assert not c.resolved("x")
        c.resolve("x")
        assert c.resolved("x")
        c.bind("x",lambda _:object(),scoped=True)
        assert not c.resolved("x")
        c.resolve("x")
        assert c.resolved("x")
    assert not c.resolved("x")
    c.instance("y",None)
    assert c.resolved("y")
