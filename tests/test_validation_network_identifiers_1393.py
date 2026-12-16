import pytest
from pyweb.validation import Validator

@pytest.mark.parametrize("rule,good,bad",[
 ("port",443,65536),
 ("mac_address","ab:cd:ef:01:23:45","ab:cd:ef"),
 ("sha256_hex","a"*64,"z"*64),
 ("base64url_unpadded","YWJj","a"),
 ("dns_label","api-1","-api"),
])
def test_identifier_rule(rule,good,bad):
    validator=Validator({"value":"required|"+rule})
    assert validator.passes({"value":good})
    assert validator.fails({"value":bad})
