from pyweb import testing_response_privacy_inventory as m
import httpx
import pytest
markers=['synthetic secret']
r=httpx.Response(200,content=b'ok',headers={'Cache-Control':'no-store'})

def test_privacy_marker_variants():
    assert 'synthetic+secret' in m.privacy_marker_variants(markers)

def test_privacy_response_components():
    assert m.privacy_response_components(r)[0]==b'ok'

def test_privacy_marker_locations():
    assert m.privacy_marker_locations(httpx.Response(200,content=b'synthetic+secret'),markers)==('body',)

def test_privacy_require_marker_free():
    assert m.privacy_require_marker_free(r,markers)

def test_privacy_marker_report():
    assert m.privacy_marker_report([r],markers)==({'index':0,'locations':()},)

def test_privacy_require_marker_batch():
    assert m.privacy_require_marker_batch([r],markers)==1

def test_privacy_no_store_report():
    assert m.privacy_no_store_report([r])==()

def test_privacy_require_sensitive_responses():
    assert m.privacy_require_sensitive_responses([r],markers)==1

def test_privacy_marker_summary():
    assert m.privacy_marker_summary([r],markers)['safe']==1

def test_privacy_require_header_value():
    assert m.privacy_require_header_value(r,'cache-control','no-store')

def test_report_does_not_reveal_secret():
    report=m.privacy_marker_report([httpx.Response(200,content=b'synthetic secret')],markers)
    assert 'synthetic secret' not in repr(report)
