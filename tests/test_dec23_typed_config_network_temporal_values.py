from datetime import date, datetime, time, timezone
from ipaddress import ip_address
from uuid import UUID
import pytest
from pyweb import typed_config as c


def test_typed_environment_values():
    env = {
        "ip": "2001:db8::1",
        "uuid": "12345678-1234-4234-8234-123456789abc",
        "date": "2026-12-23",
        "instant": "2026-12-23T08:30:00+04:30",
        "time": "12:34:56",
        "origin": "https://EXAMPLE.com:443/",
        "origins": "https://a.example, https://b.example",
        "hex": "0012ff",
        "numbers": "1, -2, 3",
        "empty": "",
    }
    assert c.ip_address_value(env, "ip") == ip_address("2001:db8::1")
    assert c.uuid_value(env, "uuid", version=4) == UUID(env["uuid"])
    assert c.date_value(env, "date") == date(2026,12,23)
    assert c.instant_value(env, "instant") == datetime(2026,12,23,4,0,tzinfo=timezone.utc)
    assert c.local_time_value(env, "time") == time(12,34,56)
    assert c.origin_value(env, "origin") == "https://example.com"
    assert c.origin_list_value(env, "origins") == ("https://a.example","https://b.example")
    assert c.hex_bytes_value(env, "hex") == bytes([0,18,255])
    assert c.integer_list_value(env, "numbers", minimum=-2) == (1,-2,3)
    assert c.optional_value(env, "missing", c.int_value, default=5) == 5
    assert c.optional_value(env, "date", c.date_value) == date(2026,12,23)
    with pytest.raises(ValueError):
        c.optional_value(env, "empty", c.int_value)
    with pytest.raises(ValueError):
        c.origin_value({"x":"https://example.com/path"},"x")
    with pytest.raises(ValueError):
        c.origin_list_value({"x":"https://example.com,https://EXAMPLE.com:443/"},"x")
    with pytest.raises(ValueError):
        c.integer_list_value({"x":"1,,2"},"x")
    with pytest.raises(ValueError):
        c.hex_bytes_value({"x":"01 02"},"x")
