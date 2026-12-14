from types import SimpleNamespace
from pyweb import Database
from pyweb.security import digest
from pyweb.passport_machine import MachineClient,MachineCredentials,MachineGrant
from pyweb.passport_introspection import introspect,revoke_client
def test_client_isolation_and_revocation():
    db=Database("sqlite://");MachineGrant.__table__.create(db.engine)
    config=MachineClient(digest("x"*43),frozenset({"read"}))
    service=MachineCredentials(db,{"one":config,"two":config},SimpleNamespace(allow=lambda key:True))
    try:
        raw=service.issue("one",["read"])["access_token"]
        assert introspect(service,"one",raw)["scope"]=="read"
        assert introspect(service,"two",raw)=={"active":False}
        assert revoke_client(service,"two")==0
        assert revoke_client(service,"one")==1
        assert introspect(service,"one",raw)=={"active":False}
    finally:db.engine.dispose()
