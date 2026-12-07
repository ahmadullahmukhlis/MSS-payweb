import pytest
from pyweb.attribute_casts import *
from enum import Enum
class Choice(Enum):
    X='x'

def test_integer():
    assert integer('12') == 12
    with pytest.raises((ValueError, TypeError)):
        integer(True)

def test_unsigned():
    assert unsigned('0') == 0
    with pytest.raises((ValueError, TypeError)):
        unsigned(-1)

def test_bounded_integer():
    assert bounded_integer('4',1,5) == 4
    with pytest.raises((ValueError, TypeError)):
        bounded_integer(6,1,5)

def test_fixed_decimal():
    assert str(fixed_decimal('1.235')) == '1.24'
    with pytest.raises((ValueError, TypeError)):
        fixed_decimal('NaN')

def test_calendar_date():
    assert calendar_date('2025-01-02').day == 2
    with pytest.raises((ValueError, TypeError)):
        calendar_date('bad')

def test_utc_datetime():
    assert utc_datetime('2025-01-01T01:00:00+01:00').hour == 0
    with pytest.raises((ValueError, TypeError)):
        utc_datetime('2025-01-01T00:00:00')

def test_uuid_value():
    assert uuid_value('00000000-0000-0000-0000-000000000001').int == 1
    with pytest.raises((ValueError, TypeError)):
        uuid_value('bad')

def test_enum_value():
    assert enum_value('x',Choice) is Choice.X
    with pytest.raises((ValueError, TypeError)):
        enum_value('y',Choice)

def test_json_object():
    assert json_object('{"x":1}') == {'x':1}
    with pytest.raises((ValueError, TypeError)):
        json_object('[]')

def test_json_array():
    assert json_array('[1]') == [1]
    with pytest.raises((ValueError, TypeError)):
        json_array('{}')

def test_binary_value():
    assert binary_value('YQ==') == b'a'
    with pytest.raises((ValueError, TypeError)):
        binary_value('!')

def test_nullable():
    assert nullable(integer)(None) is None and nullable(integer)('2') == 2
    with pytest.raises((ValueError, TypeError)):
        nullable(integer)('bad')
