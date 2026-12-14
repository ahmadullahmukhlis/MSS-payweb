import pytest
from sqlalchemy import select
from pyweb import Database
from pyweb.passport_machine import MachineCredentials,MachineGrant
from pyweb.passport_machine_retention import prune_machine_tokens

def test_prune_expired_tokens_in_bounded_batches():
    db=Database("sqlite://");MachineGrant.__table__.create(db.engine)
    service=MachineCredentials(db,{},None)
    try:
        with db.transaction() as s:
            for i,expiry in enumerate([99,100,101]):
                s.add(MachineGrant(digest=f"{i:064x}",client_id="client",scopes="read",expires=expiry))
        assert prune_machine_tokens(service,limit=1,now=100)=={"removed":1,"more":True}
        assert prune_machine_tokens(service,limit=1,now=100)=={"removed":1,"more":False}
        with db.transaction() as s:assert list(s.scalars(select(MachineGrant.expires)))==[101]
        with pytest.raises(ValueError):prune_machine_tokens(service,limit=True)
    finally:db.engine.dispose()
