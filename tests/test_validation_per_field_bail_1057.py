from pyweb.validation import Validator

def test_bail_is_per_field():
    v=Validator({"a":"bail|min:4|uppercase","b":"min:4|uppercase"},stop_on_first=False)
    errors=v.errors_for({"a":"x","b":"x"})
    assert len(errors["a"])==1
    assert len(errors["b"])==2
    assert v.passes({"a":"ABCD","b":"EFGH"})
