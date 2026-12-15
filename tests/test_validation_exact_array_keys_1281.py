import pytest
from pyweb.validation import Validator

def test_exact_array_keys():
    validator=Validator({"data":"exact_array_keys:name,id"})
    assert validator.passes({"data":{"id":1,"name":"A"}})
    assert validator.fails({"data":{"id":1}})
    assert validator.fails({"data":{"id":1,"name":"A","extra":0}})
    assert validator.fails({"data":["id","name"]})
    with pytest.raises(ValueError):Validator({"data":"exact_array_keys:name,"})
