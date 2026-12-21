from pyweb import validation_uuid_versions as m
import pytest
a='12345678-1234-4234-8234-123456789abc'
b='12345678-1234-4234-8234-123456789abd'

def test_uuid_hex():
    assert len(m.uuid_hex(a))==32

def test_uuid_from_hex():
    assert m.uuid_from_hex(m.uuid_hex(a))==a

def test_uuid_integer():
    assert m.uuid_integer(a)>0

def test_uuid_from_integer():
    assert m.uuid_from_integer(m.uuid_integer(a))==a

def test_uuid_unique():
    assert m.uuid_unique([a,b,a])==(a,b)

def test_uuid_duplicates():
    assert m.uuid_duplicates([a,b,a])==(a,)

def test_uuid_version_counts():
    assert m.uuid_version_counts([a,b])=={4:2}

def test_uuid_inventory_diff():
    assert m.uuid_inventory_diff([a],[b])['added']==(b,)

def test_uuid_sorted():
    assert m.uuid_sorted([b,a])==(a,b)

def test_uuid_require_inventory():
    assert m.uuid_require_inventory([a,b],[b,a])==(a,b)
