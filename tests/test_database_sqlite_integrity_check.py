from pyweb.database import Database
from pyweb.database_sqlite_integrity_check import quick_check
def test_check():
    assert quick_check(Database("sqlite://"))=={"healthy":True,"reported_errors":0}
