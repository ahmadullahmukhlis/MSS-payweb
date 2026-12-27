import pytest
from pyweb.request_input import RequestInput


def test_rename_fields():
    source = RequestInput({"a": 1, "b": 2})
    assert source.rename_fields({"a":"b", "b":"a"}).all() == {"b":1,"a":2}
    with pytest.raises(ValueError, match="collision"):
        source.rename_fields({"a":"b"})


def test_transform_fields():
    source = RequestInput({"a":[1], "b":None})
    result = source.transform_fields({"a":lambda v:v+[2], "missing":lambda v:1})
    assert result.all() == {"a":[1,2],"b":None}
    assert source.all() == {"a":[1],"b":None}


def test_without_fields():
    source = RequestInput({"a":1,"b":2})
    assert source.without_fields("a").all() == {"b":2}
    assert source.has("a")


def test_filter_fields():
    source = RequestInput({"a":1,"b":None,"c":False})
    assert source.filter_fields(lambda k,v:v is not None).all() == {"a":1,"c":False}
    with pytest.raises(TypeError):
        source.filter_fields(lambda k,v:1)


def test_partition_fields():
    source = RequestInput({"a":[1],"b":2})
    selected, remaining = source.partition_fields("a","missing")
    assert selected.all() == {"a":[1]}
    assert remaining.all() == {"b":2}
    selected.input("a").append(3)
    assert source.input("a") == [1]
