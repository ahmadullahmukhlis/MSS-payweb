from pyweb.log_context import *

def test_context_diff():
    assert context_diff({"a":1},{"a":2,"b":3})=={"added":("b",),"removed":(),"changed":("a",)}

def test_context_require_types():
    assert context_require_types({"count":2},{"count":int})=={"count":2}

def test_context_allow_only():
    assert context_allow_only({"a":1},["a"])=={"a":1}

def test_context_rename_fields():
    assert context_rename_fields({"a":1},{"a":"b"})=={"b":1}

def test_context_encode_bounded():
    assert context_encode_bounded({"a":1})==b'{"a":1}'

def test_context_digest():
    assert len(context_digest({"a":1}))==64

def test_context_project_record():
    assert context_project_record(logging.LogRecord("x",20,"x",1,"message",(),None),["a"])=={}

def test_context_require_disjoint():
    assert context_require_disjoint({"a":1},{"b":2})=={"a":1,"b":2}

def test_context_mask_fields():
    assert context_mask_fields({"a":"x","b":1},["a"])=={"a":"[redacted]","b":1}

def test_context_require_values():
    assert context_require_values({"a":1,"b":2},{"a":1})=={"a":1,"b":2}
