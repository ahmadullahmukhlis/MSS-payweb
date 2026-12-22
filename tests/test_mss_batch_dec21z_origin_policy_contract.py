from pyweb import http_forwarded_port as m
import pytest
rows=['https://example.com','http://example.com:8080','https://[::1]:8443']

def test_origin_host():
    assert m.origin_host(rows[0])=='example.com'

def test_origin_scheme():
    assert m.origin_scheme(rows[1])=='http'

def test_origin_default_port():
    assert m.origin_default_port(rows[0])

def test_origin_host_groups():
    assert len(m.origin_host_groups(rows)['example.com'])==2

def test_origin_https_only():
    assert m.origin_https_only(rows)==(rows[0],rows[2])

def test_origin_require_https():
    assert m.origin_require_https([rows[0]])==(rows[0],)

def test_origin_require_ports():
    assert m.origin_require_ports([rows[0]],[443])==(rows[0],)

def test_origin_inventory_digest():
    assert m.origin_inventory_digest(rows)==m.origin_inventory_digest(rows[::-1])

def test_origin_policy_report():
    assert m.origin_policy_report(rows,require_https=True)['rejected']==(rows[1],)

def test_origin_require_policy():
    assert m.origin_require_policy([rows[0]],require_https=True)==(rows[0],)

def test_non_https_denied():
    with pytest.raises(PermissionError): m.origin_require_policy(rows,require_https=True)
