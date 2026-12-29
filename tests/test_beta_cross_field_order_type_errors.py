from decimal import Decimal
from pyweb.validation import cross_field_order, cross_field_errors


def test_cross_field_order_handles_incompatible_and_unordered_values():
    rules = {"order": cross_field_order("start", "end")}
    for left, right in ((None, 2), ("1", 2), (Decimal("NaN"), Decimal("2"))):
        assert cross_field_errors({"start": left, "end": right}, rules) == {"start": ["Invalid order"]}
    assert cross_field_errors({"start": 1, "end": 2}, rules) == {}
    assert cross_field_errors({"start": 2, "end": 2}, rules) == {}
    strict = {"order": cross_field_order("start", "end", strict=True)}
    assert cross_field_errors({"start": 2, "end": 2}, strict) == {"start": ["Invalid order"]}
    assert cross_field_errors({"start": 1}, rules) == {}
