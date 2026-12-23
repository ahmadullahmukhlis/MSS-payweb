from pyweb.core_router_head_response import *
from types import SimpleNamespace
import asyncio
class RouterStub:
    def add_api_route(self,path,endpoint,**kw): self.endpoint=endpoint
def file_test():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as d:
        p=Path(d)/"a";p.write_bytes(b"123");return head_file_metadata(p)["size"]==3

def test_head_media_type():
    assert head_media_type("application/json")=="application/json"

def test_head_metadata():
    assert head_metadata({"size":3})["media_type"]=="application/octet-stream"

def test_head_headers():
    assert head_headers({"size":5,"etag":'"a"'})["ETag"]=='"a"'

def test_head_response():
    assert head_response({"size":8}).headers["content-length"]=="8"

def test_head_etag_match():
    assert head_etag_match({"size":1,"etag":'"a"'},'W/"a"')

def test_head_conditional_response():
    assert head_conditional_response({"size":2,"etag":'"x"'},'"x"').status_code==304

def test_head_file_metadata():
    assert file_test()

def test_head_bytes_metadata():
    assert head_bytes_metadata(b"abc")["size"]==3

def test_register_conditional_head():
    assert register_conditional_head(RouterStub(),"/x",lambda r:{"size":1},name="x").endpoint is not None

def test_head_not_found_response():
    assert head_not_found_response().status_code==404
