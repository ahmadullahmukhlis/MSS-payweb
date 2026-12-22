import pytest
from pyweb.api_link_header_pagination import *
U="https://example.invalid/items?filter=x"
def test_bounds():assert pagination_bounds(2,10,11)["offset"]==10
def test_count():assert pagination_expected_count(2,10,11)==1
def test_slice():assert pagination_slice(range(5),2,2)==(2,3)
def test_document():
    with pytest.raises(ValueError):pagination_document([],1,10,1)
def test_response():assert pagination_response([1],U,1,10,1).headers["cache-control"]=="no-store"
def test_allowed():assert pagination_allowed_query(U,[])=="https://example.invalid/items"
def test_url():assert "page=2" in pagination_page_url(U,2,10)
def test_nav():assert pagination_navigation(U,1,10,11)["prev"] is None
def test_auth():
    with pytest.raises(PermissionError):pagination_authorized_response([],U,1,1,0,actor=None,authorize=lambda *_:True)
def test_service():assert pagination_query_service(U,lambda s,o,l:[1],lambda s:1)(None,1,1).status_code==200
