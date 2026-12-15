import pytest
from pyweb.validation import Validator

def test_timezone_rule_rejects_invalid_keys():
    v=Validator({"zone":"required|timezone"})
    assert v.passes({"zone":"UTC"})
    assert v.passes({"zone":"Asia/Kabul"})
    for value in ("/etc/passwd","../UTC","Asia/Unknown","",42):
        assert v.fails({"zone":value})
