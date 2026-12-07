import pytest
from pyweb.typed_config import *

def test_required():
    assert required({'A':'x'},'A')=='x'
    with pytest.raises((ValueError, TypeError)):
        required({},'A')

def test_text_value():
    assert text_value({},'A','x')=='x'

def test_bool_value():
    assert bool_value({'A':'false'},'A') is False

def test_int_value():
    assert int_value({'A':'3'},'A',minimum=1)==3
    with pytest.raises((ValueError, TypeError)):
        int_value({'A':'9'},'A',maximum=3)

def test_decimal_value():
    assert str(decimal_value({'A':'1.20'},'A'))=='1.20'

def test_csv_value():
    assert csv_value({'A':'x, y'},'A')==('x','y')

def test_json_value():
    assert json_value({'A':'[1]'},'A')==[1]

def test_choice_value():
    assert choice_value({'A':'x'},'A',['x'])=='x'

def test_url_value():
    assert url_value({'A':'https://example.com'},'A')=='https://example.com'

def test_duration_seconds():
    assert duration_seconds({'A':'2h'},'A')==7200

def test_path_value():
    assert path_value({'A':'x'},'A','/tmp')==Path('/tmp/x')
    with pytest.raises((ValueError, TypeError)):
        path_value({'A':'../x'},'A','/tmp')

def test_load_schema():
    assert load_schema({'A':'3'},{'a':lambda e:int_value(e,'A')})=={'a':3}
