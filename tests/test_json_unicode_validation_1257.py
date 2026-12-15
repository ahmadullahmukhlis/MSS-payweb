from pyweb.validation import Validator

def test_json_unicode_scalar_validation():
    validator=Validator({"data":"required|json"})
    for value in (r'{"a":"\ud800"}',r'{"\udfff":1}',r'["\ud800"]'):
        assert validator.fails({"data":value})
    assert validator.passes({"data":r'{"a":"\ud83d\ude00"}'})
    assert validator.passes({"data":'{"a":"سلام"}'})
