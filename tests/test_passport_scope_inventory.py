import pytest
from pyweb import Database
from pyweb.passport_machine import MachineCredentials,MachineClient,MachineGrant
from pyweb.passport_scope_inventory import scope_inventory
def test_inventory_limits_scope_to_current_client_policy():
    db=Database("sqlite://");MachineGrant.__table__.create(db.engine)
    try:
        service=MachineCredentials(db,{"a":MachineClient("a"*64,frozenset({"read"}))},None)
        with db.transaction() as s:
            s.add_all([MachineGrant(digest="1"*64,client_id="a",scopes="read old",expires=101),MachineGrant(digest="2"*64,client_id="a",scopes="read",expires=100),MachineGrant(digest="3"*64,client_id="b",scopes="read",expires=101)])
        assert scope_inventory(service,1,"a",lambda *a:True,now=100)=={"client_id":"a","active_tokens":1,"scopes":{"read":1}}
        with pytest.raises(PermissionError):scope_inventory(service,1,"a",lambda *a:False)
    finally:db.engine.dispose()
