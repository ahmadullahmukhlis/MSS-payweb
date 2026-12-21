from pyweb import database_migration_numeric_precision_contract as m
from decimal import Decimal
import pytest
rows={'price':(8,2),'tax':(5,3)}

def test_precision_maximum():
    assert m.precision_maximum(5,2)==Decimal('999.99')

def test_precision_quantum():
    assert m.precision_quantum(5,2)==Decimal('0.01')

def test_precision_accepts():
    assert m.precision_accepts('999.990',5,2) and not m.precision_accepts('0.001',5,2)

def test_precision_integer_inventory():
    assert m.precision_integer_inventory(rows)=={'price':6,'tax':2}

def test_precision_scale_inventory():
    assert m.precision_scale_inventory(rows)=={'price':2,'tax':3}

def test_precision_can_widen():
    assert m.precision_can_widen((8,2),(10,3)) and not m.precision_can_widen((8,2),(8,3))

def test_precision_widening_plan():
    assert m.precision_widening_plan(rows,{'price':(9,2),'tax':(5,3)})=={'price':(9,2)}

def test_precision_capacity_report():
    assert m.precision_capacity_report(rows,{'price':(7,2)})['narrowed']==('price',)

def test_precision_require_safe_change():
    assert m.precision_require_safe_change(rows,rows)['narrowed']==()

def test_precision_value_report():
    assert m.precision_value_report({'price':'1.23'},rows)=={'price':True}
