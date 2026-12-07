import pytest
from pyweb.locale_formatting import *

def test_select_locale():
    assert select_locale('ps-AF',['en','ps'],'en')=='ps'

def test_locale_chain():
    assert locale_chain('ps-AF','en')==('ps-AF','ps','en')

def test_catalog_lookup():
    assert catalog_lookup({'en':{'x':'Hi'}},'ps','x')=='Hi'

def test_interpolate():
    assert interpolate('Hi :name',{'name':'Ali'})=='Hi Ali'

def test_plural_category():
    assert plural_category(2,'en')=='other'

def test_plural_message():
    assert plural_message({'one':':count item','other':':count items'},2,'en')=='2 items'

def test_direction():
    assert direction('ps-AF')=='rtl'

def test_local_digits():
    assert local_digits(12,'arabext')=='۱۲'

def test_format_decimal():
    assert format_decimal('1234.5',2,separator=',',group='.')=='1.234,50'

def test_format_calendar():
    assert format_calendar(date(2025,1,2),'dmy','/')=='02/01/2025'

def test_format_clock():
    assert format_clock(datetime(2025,1,1,13,5))=='13:05'

def test_merge_catalogs():
    assert merge_catalogs({'en':{'a':'x'}},{'en':{'b':'y'}})=={'en':{'a':'x','b':'y'}}
