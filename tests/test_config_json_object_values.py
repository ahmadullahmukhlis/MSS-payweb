import pytest
from pyweb.config_json_object_values import *
def test_object():
    assert json_object('{"a":1}')=={"a":1}
    for value in ('{"a":1,"a":2}','{"a":NaN}','{"a":1e999}','[]'):
        with pytest.raises(ValueError): json_object(value)
def test_format(): assert json_object_format({"b":2,"a":1})=='{"a":1,"b":2}'
def test_normalize(): assert json_object_normalize('{ "a": 1 }')=='{"a":1}'
def test_keys(): assert json_object_keys('{"b":2,"a":1}')==("b","a")
def test_require():
    with pytest.raises(ValueError): json_object_require('{}',["a"])
def test_select(): assert json_object_select('{"a":1,"b":2}',["b"])=={"b":2}
def test_merge(): assert json_object_merge('{"a":1}','{"a":2}')=='{"a":2}'
def test_unknown(): assert json_object_unknown('{"a":1,"b":2}',["a"])==("b",)
def test_equal(): assert json_object_equal('{"a":1,"b":2}','{"b":2,"a":1}')
def test_fields(): assert json_object_fields({"x":"{}"})=={"x":{}}
