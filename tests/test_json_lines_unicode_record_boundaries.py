import pytest
from pyweb.json_serialization import json_lines, parse_lines, strict_lines

@pytest.mark.parametrize("separator", ["\u0085", "\u2028", "\u2029"])
@pytest.mark.parametrize("parser", [parse_lines, strict_lines])
def test_unicode_separator_inside_record(separator, parser):
    records = [{"text": "first" + separator + "second"}, {"id": 2}]
    assert parser(json_lines(records)) == records

@pytest.mark.parametrize("parser", [parse_lines, strict_lines])
def test_crlf_and_blank_lines(parser):
    assert parser('{"id":1}\r\n\r\n{"id":2}\r\n') == [{"id": 1}, {"id": 2}]

def test_strict_record_budget_preserved():
    with pytest.raises(ValueError):
        strict_lines(json_lines([1, 2]), max_records=1)
