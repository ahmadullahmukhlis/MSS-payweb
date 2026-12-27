import pytest

from pyweb.validation import Validator


@pytest.mark.parametrize("rule,value,expected", [
    ("ipv6_unscoped", "2001:db8::1", True),
    ("ipv6_unscoped", "fe80::1%eth0", False),
    ("ipv6_unscoped", "127.0.0.1", False),
    ("http_header_value", "text\tvalue", True),
    ("http_header_value", "a\r\nInjected: b", False),
    ("http_header_value", "\x7f", False),
    ("http_header_value", "\u2603", False),
    ("http_header_value", "a" * 8193, False),
    ("hostname_syntax", "api.example.com.", True),
    ("hostname_syntax", "-api.example.com", False),
    ("hostname_syntax", "api..example.com", False),
    ("hostname_syntax", "a" * 64 + ".com", False),
    ("json_pointer", "", True),
    ("json_pointer", "/a~1b/~0", True),
    ("json_pointer", "/a~2b", False),
    ("json_pointer", "/a~", False),
    ("json_pointer", "a/b", False),
    ("max_utf8_bytes:4", "éé", True),
    ("max_utf8_bytes:3", "éé", False),
    ("max_utf8_bytes:4", "\ud800", False),
    ("max_utf8_bytes:0", "", True),
    ("canonical_integer_text", "-123", True),
    ("canonical_integer_text", "0", True),
    ("canonical_integer_text", "-0", False),
    ("canonical_integer_text", "01", False),
    ("canonical_integer_text", "+1", False),
    ("canonical_integer_text", 1, False),
])
def test_structured_format_rules(rule, value, expected):
    assert Validator({"value": [rule]}).passes({"value": value}) is expected


@pytest.mark.parametrize("rule", ["max_utf8_bytes", "max_utf8_bytes:-1", "max_utf8_bytes:abc", "json_pointer:x"])
def test_invalid_rule_configuration(rule):
    with pytest.raises(ValueError):
        Validator({"value": [rule]})
