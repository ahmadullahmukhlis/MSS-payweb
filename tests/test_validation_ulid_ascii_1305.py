from pyweb.validation import Validator

def test_ulid_uses_ascii_alphabet():
    validator=Validator({"id":"required|ulid"})
    assert validator.passes({"id":"0"+"K"*25})
    assert validator.passes({"id":"0"+"k"*25})
    for char in ("K","ſ","İ","ı"):
        assert validator.fails({"id":"0"+"K"*24+char})
