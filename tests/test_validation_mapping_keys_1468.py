from pyweb.validation_mapping_keys import validate_keys
def test_keys():
    assert validate_keys({})
    assert validate_keys({"a":0},required=["a"])
    assert not validate_keys({},required=["a"])
    assert not validate_keys({"a":1,"b":2},required=["a"])
    assert validate_keys({"a":1,"b":2},required=["a"],optional=["b"])
    assert not validate_keys([])
