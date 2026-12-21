from pyweb import frontend_public_config_contract as m
import pytest
data={'PUBLIC_PORT':80,'PUBLIC_DEBUG':False,'SECRET':'hidden'}
names=['PUBLIC_PORT','PUBLIC_DEBUG']

def test_public_config_count():
    assert m.public_config_count(data,allowed=names)==2

def test_public_config_remaining():
    assert m.public_config_remaining(data,allowed=names,max_bytes=100)>0

def test_public_config_types():
    assert m.public_config_types(data,allowed=names)=={'PUBLIC_DEBUG':'bool','PUBLIC_PORT':'int'}

def test_public_config_select():
    assert m.public_config_select(data,allowed=names,selection=['PUBLIC_PORT'])=={'PUBLIC_PORT':80}

def test_public_config_equal():
    assert m.public_config_equal(data,{**data,'SECRET':'other'},allowed=names)

def test_public_config_require_values():
    assert m.public_config_require_values(data,{'PUBLIC_PORT':80})=={'PUBLIC_PORT':80}

def test_public_config_schema_report():
    assert m.public_config_schema_report(data,{'PUBLIC_PORT':int})['valid']

def test_public_config_safe_report():
    assert 'json' not in m.public_config_safe_report(data,allowed=names)

def test_public_config_require_unchanged():
    assert m.public_config_require_unchanged(data,data,allowed=names)

def test_public_config_response_checked():
    assert m.public_config_response_checked(data,{'PUBLIC_PORT':int}).body==b'{"PUBLIC_PORT":80}'
