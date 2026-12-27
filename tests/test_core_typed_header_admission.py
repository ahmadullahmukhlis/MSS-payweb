import asyncio
import pytest
from enum import Enum
from decimal import Decimal
from starlette.requests import Request
from fastapi import HTTPException
from pyweb.http_structured_request_headers import *
def req(value=None):
    return Request({"type":"http","headers":[] if value is None else [(b"x-test",value.encode())]})
def test_optional_int():
    assert asyncio.run(optional_integer_header("x-test")(req())) is None
    assert asyncio.run(optional_integer_header("x-test")(req("2")))==2
def test_optional_bool():
    assert asyncio.run(optional_boolean_header("x-test")(req("false"))) is False
def test_enum():
    class Kind(Enum): A="a"
    assert asyncio.run(enum_header("x-test",Kind)(req("a"))) is Kind.A
def test_decimal():
    assert asyncio.run(decimal_header("x-test")(req("1.25")))==Decimal("1.25")
def test_unique():
    with pytest.raises(HTTPException):asyncio.run(unique_csv_header("x-test")(req("a,a")))
