from pyweb.container import Container

def test_scoped_eviction_is_local():
    c=Container()
    c.bind("x",lambda _:object(),scoped=True)
    assert not c.forget_scoped("x")
    with c.scope():
        outer=c.resolve("x")
        with c.scope():
            inner=c.resolve("x")
            assert c.forget_scoped("x")
            assert c.resolve("x") is not inner
        assert c.resolve("x") is outer
        assert c.forget_scoped("x")
        assert c.resolve("x") is not outer
