from itertools import repeat
import pytest
from pyweb.http_link_header_parser import parse_links,relation_target,same_origin_relation_map

def test_map():
    links=parse_links(['</items?page=2>; rel="next", </items?page=1>; rel="first"'])
    assert same_origin_relation_map("https://example.org/items",iter(links),["Next","first","prev"])=={"next":"https://example.org/items?page=2","first":"https://example.org/items?page=1","prev":None}
    with pytest.raises(ValueError):same_origin_relation_map("https://example.org",links,["next","NEXT"])
    with pytest.raises(ValueError):relation_target(repeat(links[0]),"next")

def test_external_denied():
    links=parse_links(['<https://other.example/items>; rel="next"'])
    with pytest.raises(PermissionError):same_origin_relation_map("https://example.org",links,["next"])
