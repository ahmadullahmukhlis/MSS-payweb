import pytest
from starlette.routing import Mount,Route,WebSocketRoute
from pyweb.http_allow_header import (
    parse_allow,allow_header,allow_union,with_options,allow_route_inventory,
)

async def endpoint(request):
    pass

def test_allow_empty_elements_and_whitespace():
    assert parse_allow(", GET, , POST, ")==("GET","POST")
    assert parse_allow(" , ")==()

@pytest.mark.parametrize("raw",["GET\\r\\n","GET,\\x00","GET, get",","*128])
def test_invalid_allow(raw):
    with pytest.raises(ValueError):
        parse_allow(raw)

def test_bytes_not_method_inventory():
    with pytest.raises(TypeError):
        allow_header(b"GET")

def test_options_deduplicated_at_capacity():
    methods={"OPTIONS",*["X"+str(i) for i in range(127)]}
    assert len(parse_allow(with_options(methods)))==128

def test_nested_mounts_opt_in():
    routes=[Route("/root",endpoint,methods=["GET"]),
            Mount("/api",routes=[Mount("/v1",routes=[
                Route("/items",endpoint,methods=["GET"]),
                Route("/items",endpoint,methods=["POST"]),
                WebSocketRoute("/ws",endpoint),
            ])])]
    assert allow_route_inventory(routes)=={"/root":"GET, HEAD"}
    assert allow_route_inventory(routes,include_mounts=True)=={
        "/root":"GET, HEAD","/api/v1/items":"GET, HEAD, POST"}

def test_mounted_inventory_cycle_and_budget():
    class Node:
        path="/x"
        methods=None
    node=Node()
    node.routes=[node]
    with pytest.raises(ValueError,match="Cyclic"):
        allow_route_inventory([node],include_mounts=True)
    with pytest.raises(ValueError,match="budget"):
        allow_route_inventory([Route("/x",endpoint)]*1001)

def test_union_deduplication():
    assert allow_union("GET, HEAD","GET, POST")=="GET, HEAD, POST"
