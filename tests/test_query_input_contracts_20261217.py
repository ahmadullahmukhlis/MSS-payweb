import pytest
from pyweb import api_request_query_allowlist as m

def test_query_values():
    from starlette.datastructures import QueryParams
    assert m.query_values(QueryParams("x=1&x=2"),"x")==["1","2"]

def test_single_value():
    from starlette.datastructures import QueryParams
    with pytest.raises(m.HTTPException):
        m.single_value(QueryParams("x=1&x=2"),"x")

def test_required_value():
    from starlette.datastructures import QueryParams
    with pytest.raises(m.HTTPException):
        m.required_value(QueryParams("x="),"x")

def test_int_parameter():
    from starlette.datastructures import QueryParams
    assert m.int_parameter(QueryParams("x=10"),"x")==10

def test_bool_parameter():
    from starlette.datastructures import QueryParams
    assert m.bool_parameter(QueryParams("x=false"),"x") is False

def test_choice_parameter():
    from starlette.datastructures import QueryParams
    assert m.choice_parameter(QueryParams("x=asc"),"x",["asc","desc"])=="asc"

def test_date_parameter():
    from starlette.datastructures import QueryParams
    assert str(m.date_parameter(QueryParams("x=2026-12-17"),"x"))=="2026-12-17"

def test_uuid_parameter():
    from starlette.datastructures import QueryParams
    assert str(m.uuid_parameter(QueryParams("x=12345678-1234-1234-1234-123456789abc"),"x"))=="12345678-1234-1234-1234-123456789abc"

def test_unique_list_parameter():
    from starlette.datastructures import QueryParams
    assert m.unique_list_parameter(QueryParams("x=a&x=b"),"x")==("a","b")

def test_bounded_text_parameter():
    from starlette.datastructures import QueryParams
    with pytest.raises(m.HTTPException):
        m.bounded_text_parameter(QueryParams("x=%C3%A9"),"x",1)
