import pytest
from pyweb.ai_stream import *

def test_stream_text_budget():
    assert stream_text_budget(1024)==1024

def test_stream_collect():
    assert stream_collect(iter(["a","b"]))=="ab"

def test_stream_collect_report():
    assert stream_collect_report(["é"])["bytes"]==2

def test_stream_require_digest():
    assert stream_require_digest(["abc"],__import__("hashlib").sha256(b"abc").hexdigest())=="abc"

def test_stream_complete():
    assert complete_test()

def test_stream_complete_json():
    assert json_test()

def test_stream_publish():
    assert stream_publish(["a","b"],str.upper)=="AB"

def test_stream_lines():
    assert stream_lines(["a\n","b"])==("a","b")

def test_stream_nonempty():
    assert stream_nonempty(["a"])=="a"

def test_stream_checked_transform():
    assert stream_checked_transform(["abc"],str.upper)=="ABC"

from unittest.mock import patch
def complete_test():
    with patch("pyweb.ai_stream.stream_text",return_value=(v for v in ["a","b"])):
        return stream_complete(None,[])=="ab"
def json_test():
    from pydantic import BaseModel,ConfigDict
    class Output(BaseModel):
        model_config=ConfigDict(extra="forbid")
        count:int
    # Patch the input path; test schema validation without a remote provider.
    with patch("pyweb.ai_stream.stream_text",return_value=(v for v in ['{"count":1}'])):
        return stream_complete_json(None,[],Output).count==1
def test_no_partial_publication():
    def failed():
        yield "partial"
        raise ValueError("Incomplete")
    writes=[]
    with pytest.raises(ValueError): stream_publish(failed(),writes.append)
    assert writes==[]
def test_output_budget():
    with pytest.raises(ValueError): stream_collect(["abc"],maximum=2)
