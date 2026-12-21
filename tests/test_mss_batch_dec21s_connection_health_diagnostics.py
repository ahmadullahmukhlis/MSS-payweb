from pyweb.database_multi_connection_registry import Connections
import pytest

@pytest.fixture
def c():
    conn=Connections({'default':'sqlite://','report':'sqlite://'})
    try: yield conn
    finally: conn.close()

def test_count(c):
    assert c.count()==2

def test_has_all(c):
    assert c.has_all(['default','report'])

def test_has_any(c):
    assert c.has_any(['report','other'])

def test_selected_dialects(c):
    assert c.selected_dialects(['report'])=={'report':'sqlite'}

def test_dialect_counts(c):
    assert c.dialect_counts()=={'sqlite':2}

def test_ping(c):
    assert c.ping('report')

def test_health_report(c):
    assert c.health_report()['default']=={'healthy':True,'error_type':None}

def test_require_healthy(c):
    assert c.require_healthy(['report'])['report']['healthy']

def test_with_default(c):
    assert c.with_default('report').default_name()=='report' and c.default_name()=='default'

def test_transaction_results(c):
    assert c.transaction_results({'report':lambda session:session.in_transaction()})=={'report':True}

def test_missing(c):
    with pytest.raises(KeyError): c.require_healthy(['missing'])
