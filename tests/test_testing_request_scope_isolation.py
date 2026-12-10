import pytest
from pyweb.container import Container
from pyweb.testing_request_scope_isolation import assert_scoped_isolation
def test_scope():
    c=Container()
    c.bind("request",lambda c:object(),scoped=True)
    assert assert_scoped_isolation(c,"request")
    c.bind("global",lambda c:object(),singleton=True)
    with pytest.raises(AssertionError):assert_scoped_isolation(c,"global")
