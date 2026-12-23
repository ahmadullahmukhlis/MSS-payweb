from decimal import Decimal
import pytest
from pyweb import locale_formatting as l

def test_locale_language():
    assert l.locale_language('ps_AF')=='ps'

def test_locale_is_supported():
    assert l.locale_is_supported('ps_AF',['ps-af'])

def test_catalog_source_locale():
    assert l.catalog_source_locale({'en':{'x':'X'}},'ps','x')=='en'

def test_catalog_required_lookup():
    assert l.catalog_required_lookup({'en':{'x':'X'}},'ps','x')=='X'

def test_catalog_translate_many():
    assert l.catalog_translate_many({'en':{'x':'X'}},'ps',['x','y'])=={'x':'X','y':'y'}

def test_catalog_render_many():
    assert l.catalog_render_many({'en':{'x':'Hi :name'}},'ps',{'x':{'name':'Ali'}})=={'x':'Hi Ali'}

def test_format_local_decimal():
    assert l.format_local_decimal('12.5',1,system='arab')=='١٢.٥'

def test_format_local_calendar():
    from datetime import date
    assert l.format_local_calendar(date(2026,1,2),system='arabext')=='۲۰۲۶-۰۱-۰۲'

def test_format_local_clock():
    from datetime import time
    assert l.format_local_clock(time(12,30),system='arab')=='١٢:٣٠'

def test_locale_catalog_summary():
    assert l.locale_catalog_summary({'en':{'x':'X'},'ps':{}})['ps']['missing']==('x',)
