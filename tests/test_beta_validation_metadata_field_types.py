import pytest
from pyweb.validation import Validator


def test_metadata_selectors_reject_unknown_and_unhashable_fields():
    validator=Validator({"name":"required|string"})
    for method in (validator.rule_count,validator.bail_enabled,validator.rule_messages):
        for field in ([],{},None,1,"unknown"):
            with pytest.raises(KeyError):
                method(field)
    assert validator.rule_count("name")==1
    assert validator.rule_messages("name")==("Must be string.",)
    assert validator.bail_enabled("name") is False
