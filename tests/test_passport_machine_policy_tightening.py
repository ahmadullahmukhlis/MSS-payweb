import pytest
from types import SimpleNamespace
from pyweb.passport_machine import MachineCredentials
from pyweb.passport_machine_scope import require_machine_policy_tightening

def test_policy_tightening():
    service=object.__new__(MachineCredentials)
    service.clients={k:SimpleNamespace(scopes=frozenset(("read","write"))) for k in ("a","b","c")}
    before={"a":["read"],"b":["read"]}
    assert require_machine_policy_tightening(service,before,{"a":["read","write"]})=={"a":frozenset(("read","write"))}
    with pytest.raises(PermissionError):
        require_machine_policy_tightening(service,before,{"a":["write"]})
    with pytest.raises(PermissionError):
        require_machine_policy_tightening(service,before,{"c":["read"]})
