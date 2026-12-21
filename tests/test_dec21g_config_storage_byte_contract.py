from pyweb.config_byte_quantities import quantity_range, format_quantity, quantity_sum, quantity_remaining, quantity_fits, quantity_fields, quantity_chunks, quantity_align, quantity_ratio, quantity_partition

def test_quantity_range():
    assert quantity_range('2MiB',maximum='3MiB')==2097152


def test_format_quantity():
    assert format_quantity(2097152)=='2MiB'


def test_quantity_sum():
    assert quantity_sum(['1KiB','1B'])==1025


def test_quantity_remaining():
    assert quantity_remaining('2KiB','1KiB')==1024


def test_quantity_fits():
    assert quantity_fits('1KiB',100,924)


def test_quantity_fields():
    assert quantity_fields({'limit':'1KiB'},['limit'])=={'limit':1024}


def test_quantity_chunks():
    assert quantity_chunks(1025,'1KiB')==2


def test_quantity_align():
    assert quantity_align(1025,'1KiB')==2048


def test_quantity_ratio():
    assert quantity_ratio(1,4)==.25


def test_quantity_partition():
    assert quantity_partition(10,3)==(4,3,3)
