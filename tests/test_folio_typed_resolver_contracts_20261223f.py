import pytest
from pyweb import folio_binding as m
from datetime import date
from uuid import UUID

def test_slug_parameter():
    assert m.slug_parameter('new-item')=='new-item'

def test_uuid_parameter():
    assert isinstance(m.uuid_parameter('123e4567-e89b-42d3-a456-426614174000'),UUID)

def test_date_parameter():
    assert m.date_parameter('2026-12-23')==date(2026,12,23)

def test_enum_parameter():
    with pytest.raises(m.HTTPException):m.enum_parameter(['draft'])('unknown')

def test_typed_resolver():
    assert m.typed_resolver(m.positive_id,lambda req,n:n*2)(None,'2')==4

def test_authorized_resolver():
    with pytest.raises(m.HTTPException):m.authorized_resolver(lambda *a:1,lambda *a:False)(None,'x')

def test_binding_registry():
    with pytest.raises(ValueError):m.binding_registry('.',[])

def test_binding_coverage():
    assert callable(m.binding_coverage)

def test_require_binding_coverage():
    assert callable(m.require_binding_coverage)

def test_strict_bound_pages():
    with pytest.raises(ValueError):m.strict_bound_pages('.',authorize=None,bindings={})
