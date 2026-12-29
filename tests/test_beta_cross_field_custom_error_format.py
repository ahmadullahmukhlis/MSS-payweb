import pytest
from pyweb.validation import Validator,ValidationError,cross_field_validate,cross_field_order,cross_field_report


def test_cross_field_messages_and_rule_inventory_validation():
    validator=Validator({"start":"required|integer","end":"required|integer"}).with_messages({
        ("start","Invalid order"):"Invalid :attribute."
    }).with_attributes({"start":"start date"})
    rules={"order":cross_field_order("start","end")}
    with pytest.raises(ValidationError) as exc:
        cross_field_validate(validator,{"start":2,"end":1},rules)
    assert exc.value.errors=={"start":["Invalid start date."]}
    assert cross_field_report(validator,{"start":1,"end":2},rules)=={"valid":True,"errors":{}}
    with pytest.raises(ValueError,match="Invalid rule inventory"):
        cross_field_validate(validator,{}, {})
