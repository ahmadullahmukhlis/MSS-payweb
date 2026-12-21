import pytest
from pyweb import attribute_casts as c

def test_strict_integer():
    assert c.strict_integer(0) == 0
    with pytest.raises(ValueError):
        c.strict_integer(True)


def test_strict_float():
    assert c.strict_float(1.0) == 1.0
    with pytest.raises(ValueError):
        c.strict_float(float('inf'))


def test_ascii_string():
    assert c.ascii_string('abc') == 'abc'
    with pytest.raises(ValueError):
        c.ascii_string('é')


def test_utf8_string():
    assert c.utf8_string('é',maximum=2) == 'é'
    with pytest.raises(ValueError):
        c.utf8_string('é',maximum=1)


def test_percentage():
    assert c.percentage('12.5') == c.Decimal('12.5')
    with pytest.raises(ValueError):
        c.percentage('101')


def test_bounded_list():
    assert c.bounded_list(['1'], c.integer, minimum=1) == [1]
    with pytest.raises(ValueError):
        c.bounded_list([], c.integer, minimum=1)


def test_distinct_tuple():
    assert c.distinct_tuple(['1','2'],c.integer) == (1,2)
    with pytest.raises(ValueError):
        c.distinct_tuple(['1',1],c.integer)


def test_pair_of():
    assert c.pair_of(['1',' x '],c.integer,c.trimmed_string) == (1,'x')
    with pytest.raises(ValueError):
        c.pair_of([],c.integer,c.integer)


def test_canonical_date():
    assert c.canonical_date('2026-01-01').isoformat() == '2026-01-01'
    with pytest.raises(ValueError):
        c.canonical_date('20260101')


def test_timestamp_milliseconds():
    assert c.timestamp_milliseconds(1234).isoformat() == '1970-01-01T00:00:01.234000+00:00'
    with pytest.raises(ValueError):
        c.timestamp_milliseconds(True)
