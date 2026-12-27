import pytest
from pyweb.validation import Validator,cross_field_batch_report,cross_field_order

def test_batch_report():
    validator=Validator({"a":"required|integer","b":"required|integer"})
    rules={"order":cross_field_order("a","b")}
    result=cross_field_batch_report(validator,[{"a":1,"b":2},{"a":3,"b":2},{"b":1}],rules)
    assert result["valid"]=={0:{"a":1,"b":2}}
    assert set(result["errors"])=={1,2}
    assert "a" in result["errors"][1]

def test_budget():
    with pytest.raises(ValueError):
        cross_field_batch_report(Validator({"a":"integer","b":"integer"}),[{},{}],{"order":cross_field_order("a","b")},maximum=1)
