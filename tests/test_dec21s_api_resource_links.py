import pytest
from starlette.responses import Response
from pyweb import api_resource_links as l
A="https://example.com/a"; B="https://example.com/b"
def test_urls(): assert l.link_urls({"self":A})=={"self":A}
def test_select(): assert l.link_select({"self":A,"next":B},"next")=={"next":B}
def test_require():
    with pytest.raises(ValueError): l.link_require({"self":A},"next")
def test_merge():
    assert l.link_merge({"self":A},{"next":B})=={"self":A,"next":B}
    with pytest.raises(ValueError): l.link_merge({"self":A},{"self":B})
def test_without(): assert l.link_without({"self":A,"next":B},"next")=={"self":A}
def test_origin(): assert l.link_origin(A)=="https://example.com"
def test_same_origin():
    assert l.link_same_origin({"self":A},"https://example.com")=={"self":A}
    with pytest.raises(ValueError): l.link_same_origin({"self":A},"https://other.example")
def test_document(): assert l.link_document({"id":1},{"self":A})=={"id":1,"links":{"self":{"href":A}}}
def test_header(): assert l.link_header({"self":A})==f'<{A}>; rel="self"'
def test_apply(): assert l.apply_link_header(Response(),{"self":A}).headers["link"]==f'<{A}>; rel="self"'
