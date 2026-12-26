import pytest
from uuid import UUID
from pyweb.config_uuid_values import *
V="123e4567-e89b-42d3-a456-426614174000"
def test_value():
    assert uuid_value(V)==UUID(V)
    with pytest.raises(ValueError): uuid_value(V.replace("-",""))
def test_format(): assert uuid_format(V.upper())==V
def test_bytes(): assert uuid_bytes(V)==UUID(V).bytes
def test_from_bytes(): assert uuid_from_bytes(UUID(V).bytes)==UUID(V)
def test_integer(): assert uuid_integer(V)==UUID(V).int
def test_from_integer(): assert uuid_from_integer(UUID(V).int)==UUID(V)
def test_version(): assert uuid_version(V)==4
def test_require():
    assert uuid_require_version(V,4)==UUID(V)
    with pytest.raises(ValueError): uuid_require_version(V,1)
def test_nonzero():
    with pytest.raises(ValueError): uuid_nonzero(UUID(int=0))
def test_fields(): assert uuid_fields({"id":V})=={"id":UUID(V)}
