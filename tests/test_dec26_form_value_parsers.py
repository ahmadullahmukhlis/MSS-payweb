from datetime import date, datetime, time, timezone
from decimal import Decimal
from ipaddress import IPv4Address
from uuid import UUID
from urllib.parse import urlencode

import pytest

from pyweb import form_value_parsers as p
from pyweb.form_typed_fields import Field, form_typed_result
from pyweb.form_urlencoded import FormData


@pytest.mark.parametrize("parser,raw,expected,bad", [
    (p.checkbox, "false", False, "maybe"),
    (p.integer(minimum=0, maximum=10), "10", 10, "11"),
    (p.decimal_number(precision=5, scale=2), "123.45", Decimal("123.45"), "1234.56"),
    (p.calendar_date, "2024-02-29", date(2024, 2, 29), "2023-02-29"),
    (p.local_time, "13:04", time(13, 4), "13:04Z"),
    (p.local_datetime, "2024-02-29T13:04", datetime(2024, 2, 29, 13, 4), "2024-02-29T13:04Z"),
    (p.utc_instant, "2024-02-29T13:04:00+01:00", datetime(2024, 2, 29, 12, 4, tzinfo=timezone.utc), "2024-02-29T13:04:00"),
    (p.uuid_value(), "550e8400-e29b-41d4-a716-446655440000", UUID("550e8400-e29b-41d4-a716-446655440000"), "not-a-uuid"),
    (p.choice(["draft", "active"]), "active", "active", "deleted"),
    (p.network_address(version=4), "192.0.2.1", IPv4Address("192.0.2.1"), "::1"),
])
def test_parsers(parser, raw, expected, bad):
    assert parser(raw) == expected
    with pytest.raises(ValueError):
        parser(bad)


def test_form_contract_integration():
    raw = urlencode({"enabled": "false", "quantity": "2", "cost": "3.25"})
    fields = {"enabled": Field(p.checkbox), "quantity": Field(p.integer(minimum=1)),
              "cost": Field(p.decimal_number())}
    assert form_typed_result(FormData(raw), fields) == {
        "enabled": False, "quantity": 2, "cost": Decimal("3.25")}
