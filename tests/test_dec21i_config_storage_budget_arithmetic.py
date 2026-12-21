from pyweb.config_byte_quantities import quantity_difference, quantity_multiply, quantity_split, quantity_percentage, quantity_budget_report, quantity_require_budget, quantity_budget_fields, quantity_transfer_seconds, quantity_allocation, quantity_parse_config

def test_quantity_difference():
    assert quantity_difference('2KiB','1KiB')==1024


def test_quantity_multiply():
    assert quantity_multiply('1KiB',3)==3072


def test_quantity_split():
    assert quantity_split('3KiB',block_size='2KiB')==(1,1024)


def test_quantity_percentage():
    assert quantity_percentage('1KiB',5000)==512


def test_quantity_budget_report():
    assert quantity_budget_report(100,30,20)['remaining']==50


def test_quantity_require_budget():
    assert quantity_require_budget(100,30,20)['fits']


def test_quantity_budget_fields():
    assert quantity_budget_fields({'a':'1KiB'},{'a':'2KiB'})['a']['remaining']==1024


def test_quantity_transfer_seconds():
    assert quantity_transfer_seconds('1KiB',512)==2


def test_quantity_allocation():
    assert quantity_allocation(100,{'a':30,'b':20})['remaining']==50


def test_quantity_parse_config():
    assert quantity_parse_config({}, {'upload':'1MiB'})['upload']==1048576
