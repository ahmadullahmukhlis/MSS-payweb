import pytest
from pyweb.validation import Validator, cross_field_order, cross_field_batch, cross_field_batch_report


@pytest.mark.parametrize("helper", [cross_field_batch, cross_field_batch_report])
def test_cross_field_batch_validates_inventory_before_consumption(helper):
    validator = Validator({"start":"required|integer","end":"required|integer"})
    rules = {"order":cross_field_order("start","end")}
    for invalid in (None, 1, "text", b"text", {"start": 1}):
        with pytest.raises(ValueError, match="Invalid batch"):
            helper(validator, invalid, rules)
    with pytest.raises(ValueError, match="Batch too large"):
        helper(validator, iter([{},{}]), rules, maximum=1)
    with pytest.raises(ValueError):
        helper(validator, [], {})
    result = helper(validator, iter([{"start":1,"end":2}]), rules)
    assert result


def test_cross_field_batch_report_keeps_original_indexes():
    validator = Validator({"start":"required|integer","end":"required|integer"})
    rules = {"order":cross_field_order("start","end")}
    report = cross_field_batch_report(validator, [{"start":2,"end":1},{"start":1,"end":2}], rules)
    assert report["valid"] == {1:{"start":1,"end":2}}
    assert report["errors"] == {0:{"start":["Invalid order"]}}
