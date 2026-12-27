import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.recovery import RecoveryCodes

def test_inventory():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        c.exec_driver_sql("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        c.exec_driver_sql("INSERT INTO users VALUES (1),(2),(3)")
        c.exec_driver_sql("CREATE TABLE mfa_recovery_codes (digest VARCHAR(64) PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id))")
    with Session(engine) as s:
        codes=RecoveryCodes.replace(s,1,3)
        RecoveryCodes.replace(s,2,1)
        s.flush()
        assert RecoveryCodes.counts(s,[3,1,2])=={3:0,1:3,2:1}
        assert RecoveryCodes.health(s,1)=={"remaining":3,"depleted":False,"rotation_recommended":False}
        assert RecoveryCodes.consume(s,1,codes[0])
        assert RecoveryCodes.health(s,1)["rotation_recommended"]
        assert RecoveryCodes.health(s,3)["depleted"]
        for ids in ([],[True],[1,1],[0]):
            with pytest.raises(ValueError):RecoveryCodes.counts(s,ids)
        with pytest.raises(ValueError):RecoveryCodes.health(s,1,minimum=True)
