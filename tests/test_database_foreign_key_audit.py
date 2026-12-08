from pyweb.database import Database
from pyweb.database_foreign_key_audit import audit_foreign_keys

def test_clean():
    db=Database("sqlite://")
    assert audit_foreign_keys(db)=={"violations":[],"truncated":False}
