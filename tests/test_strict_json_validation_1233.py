from pyweb.validation import Validator

def test_json_rules_reject_ambiguous_values():
    for rule in ("json","json_object"):
        validator=Validator({"data":"required|"+rule})
        assert validator.passes({"data":'{"a":1}'})
        for value in ('{"a":1,"a":2}','{"a":1e999}','{"a":NaN}',chr(0xd800)," "*1048577):
            assert validator.fails({"data":value})
    assert Validator({"data":"json"}).passes({"data":"[1,2]"})
    assert Validator({"data":"json_object"}).fails({"data":"[1,2]"})
