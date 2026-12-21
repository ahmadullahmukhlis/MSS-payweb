import pytest
from pyweb.database import Database
from pyweb import database_transaction_isolation as i
@pytest.fixture
def db():
    d=Database("sqlite://");yield d;d.dispose()
def test_levels(): assert i.isolation_levels("sqlite")==("SERIALIZABLE","READ UNCOMMITTED")
def test_normalize(): assert i.normalize_isolation("read_committed")=="READ COMMITTED"
def test_supported(): assert not i.isolation_supported("sqlite","READ COMMITTED")
def test_require(db):
    with pytest.raises(ValueError): i.isolation_require(db,"READ COMMITTED")
def test_effective(db):
    with db.transaction() as s: assert i.isolation_effective(s)=="SERIALIZABLE"
def test_default(db): assert i.isolation_default(db)=="SERIALIZABLE"
def test_run(db): assert i.isolation_run(db,"SERIALIZABLE",lambda s:i.isolation_effective(s))=="SERIALIZABLE"
def test_dependency(db):
    g=i.isolation_dependency(db,"SERIALIZABLE")();assert next(g).in_transaction();g.close()
def test_report(db): assert i.isolation_report(db,"READ COMMITTED")["supported"] is False
def test_serializable(db): assert i.isolation_serializable(db,lambda s:42)==42
