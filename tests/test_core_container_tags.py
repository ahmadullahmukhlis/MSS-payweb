import pytest
from pyweb.container import Container


def test_tag_order_and_deduplication():
    c = Container()
    c.instance("a", 1)
    c.instance("b", 2)
    c.tag(["b", "a"], "handlers").tag(["b"], "handlers")
    assert c.tagged_keys("handlers") == ("b", "a")


def test_tag_registration_preflight():
    c = Container()
    c.instance("a", 1)
    with pytest.raises(KeyError):
        c.tag(["a", "missing"], "handlers")
    assert c.tagged_keys("handlers") == ()


def test_tagged_preserves_lifetime():
    c = Container()
    c.scoped("a", lambda _: object())
    c.tag(["a"], "handlers")
    with pytest.raises(RuntimeError):
        c.tagged("handlers")
    with c.scope():
        first = c.tagged("handlers")[0]
        assert c.tagged("handlers")[0] is first
    with c.scope():
        assert c.tagged("handlers")[0] is not first


def test_untag_and_reverse_lookup():
    c = Container()
    c.instance("a", 1)
    c.tag(["a"], "first", "second")
    assert c.tags_for("a") == ("first", "second")
    assert c.untag(["a"], "first") == ("a",)
    assert c.tags_for("a") == ("second",)


def test_unbind_removes_membership():
    c = Container()
    c.instance("a", 1)
    c.tag(["a"], "handlers")
    c.unbind("a")
    c.instance("a", 2)
    assert c.tagged("handlers") == ()
