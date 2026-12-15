from pyweb.validation import Validator

def test_errors_for_is_request_local():
    v=Validator({"name":"required|string"})
    errors=v.errors_for({})
    assert "name" in errors
    errors["name"].clear()
    assert v.errors_for({})["name"]
    assert v.errors_for({"name":"valid"})=={}
    assert v.errors_for(None)=={"_payload":["Must be an object."]}
