from pyweb.attribute_casts import integer, boolean_strict, finite_float, nonempty_string, time_value, timestamp_seconds, ip_address_value, network_value, enum_name, list_of, mapping_values
from datetime import datetime,time,timezone
from enum import Enum

class Status(Enum):
    ACTIVE='active'

def test_boolean_strict():
    assert boolean_strict(True) == True

def test_finite_float():
    assert finite_float('1.25') == 1.25

def test_nonempty_string():
    assert nonempty_string('a') == 'a'

def test_time_value():
    assert time_value('13:45') == time(13,45)

def test_timestamp_seconds():
    assert timestamp_seconds(0) == datetime(1970,1,1,tzinfo=timezone.utc)

def test_ip_address_value():
    assert str(ip_address_value('2001:0db8::1')) == '2001:db8::1'

def test_network_value():
    assert str(network_value('192.0.2.0/24')) == '192.0.2.0/24'

def test_enum_name():
    assert enum_name('ACTIVE',Status) == Status.ACTIVE

def test_list_of():
    assert list_of(['1','2'],integer) == [1,2]

def test_mapping_values():
    assert mapping_values({'a':'1'},integer) == {'a':1}
