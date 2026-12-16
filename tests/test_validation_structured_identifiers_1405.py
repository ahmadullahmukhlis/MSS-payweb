import pytest
from pyweb.validation import Validator

@pytest.mark.parametrize("rule,good,bad",[
 ("sha512_hex","a"*128,"a"*127),
 ("ascii_identifier","_user2","2user"),
 ("country_code_syntax","AF","af"),
 ("currency_code_syntax","AFN","AF"),
 ("e164_syntax","+93700123456","+03700123456"),
])
def test_identifier_rule(rule,good,bad):
    validator=Validator({"value":"required|"+rule})
    assert validator.passes({"value":good})
    assert validator.fails({"value":bad})
