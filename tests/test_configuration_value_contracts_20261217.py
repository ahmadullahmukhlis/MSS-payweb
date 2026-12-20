import pytest
from pyweb import typed_config as m

def test_bounded_text():
    with pytest.raises(ValueError):
        m.bounded_text({"X":"é"},"X",maximum=1)

def test_port_value():
    assert m.port_value({"PORT":"443"},"PORT")==443

def test_percentage_value():
    assert str(m.percentage_value({"X":"12.5"},"X"))=="12.5"

def test_byte_size_value():
    assert m.byte_size_value({"X":"2MiB"},"X")==2097152

def test_timezone_value():
    assert m.timezone_value({"TZ":"Asia/Kabul"},"TZ").key=="Asia/Kabul"

def test_network_value():
    assert str(m.network_value({"NET":"10.0.0.0/24"},"NET"))=="10.0.0.0/24"

def test_unique_csv_value():
    with pytest.raises(ValueError):
        m.unique_csv_value({"X":"a,a"},"X")

def test_mapping_value():
    assert m.mapping_value({"X":'{"a":1}'},"X")=={"a":1}

def test_list_value():
    assert m.list_value({"X":"[1,2]"},"X")==[1,2]

def test_enum_value():
    from enum import Enum
    class E(Enum):
        LIVE="live"
    assert m.enum_value({"X":"live"},"X",E) is E.LIVE
