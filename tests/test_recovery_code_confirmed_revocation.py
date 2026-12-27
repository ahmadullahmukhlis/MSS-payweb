import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from sqlalchemy.orm import Session
from pyweb.recovery import RecoveryCode,RecoveryCodes

def test_owner_scoped_revocation():
    engine=create_engine("sqlite://")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        conn.exec_driver_sql("INSERT INTO users VALUES (1),(2)")
        conn.exec_driver_sql("CREATE TABLE mfa_recovery_codes (digest VARCHAR(64) PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id))")
    with Session(engine) as s:
        a=RecoveryCodes.replace(s,1,3)
        b=RecoveryCodes.replace(s,2,2)
        s.flush()
        with pytest.raises(PermissionError):RecoveryCodes.revoke_all(s,1)
        with pytest.raises(ValueError):RecoveryCodes.revoke_selected(s,1,[a[0],a[0]],confirmed=True)
        assert RecoveryCodes.revoke_selected(s,1,[a[0],b[0]],confirmed=True)==1
        assert not RecoveryCodes.consume(s,1,a[0])
        assert RecoveryCodes.count(s,2)==2
        assert RecoveryCodes.revoke_all(s,1,confirmed=True)==2
        assert RecoveryCodes.count(s,1)==0
        assert RecoveryCodes.consume(s,2,b[0])
        s.rollback()
