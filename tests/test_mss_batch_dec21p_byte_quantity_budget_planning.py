from pyweb import config_byte_quantities as m
from fractions import Fraction
import pytest

def test_quantity_minimum():
    assert m.quantity_minimum('1KiB','1KB')==1000

def test_quantity_maximum():
    assert m.quantity_maximum('1KiB','1KB')==1024

def test_quantity_clamp():
    assert m.quantity_clamp('2KiB',maximum='1KiB')==1024

def test_quantity_average():
    assert m.quantity_average([1,2])==Fraction(3,2)

def test_quantity_chunk_sizes():
    assert m.quantity_chunk_sizes(10,4)==(4,4,2)

def test_quantity_block_waste():
    assert m.quantity_block_waste(10,4)==2

def test_quantity_overage():
    assert m.quantity_overage(10,8,5)==3

def test_quantity_required_rate():
    assert m.quantity_required_rate('1KB',4)==250

def test_quantity_budget_utilization():
    assert m.quantity_budget_utilization(100,25)==Fraction(1,4)

def test_quantity_weighted_partition():
    assert m.quantity_weighted_partition(10,[1,2])==(3,7)
