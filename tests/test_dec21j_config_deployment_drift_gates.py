from pyweb.config import Settings
from pyweb.config_public_drift_report import public_drift

from pyweb.config_public_drift_report import drift_document, drift_from_document, drift_require_ready, drift_json, drift_fleet, drift_fleet_report, drift_fleet_gate, drift_field_counts, drift_public_gate, drift_health_check

def test_drift_document():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_document(d)['critical']==['debug']


def test_drift_from_document():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_from_document(drift_document(d))==d


def test_drift_require_ready():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_require_ready(public_drift(a,a)).ready


def test_drift_json():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert 'database_url' not in drift_json(d)


def test_drift_fleet():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_fleet(a,{'node':b})['node']==d


def test_drift_fleet_report():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_fleet_report(a,{'node':b})['unready']==('node',)


def test_drift_fleet_gate():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_fleet_gate(a,{'node':a})['ready']


def test_drift_field_counts():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_field_counts(a,{'node':b})=={'debug':1}


def test_drift_public_gate():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_public_gate(a,a).ready


def test_drift_health_check():
    a=Settings();b=Settings(debug=True);d=public_drift(a,b)
    assert drift_health_check(a,lambda:a)()
