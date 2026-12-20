import pytest
from pyweb.orm_mass_assignment_policy import AssignmentPolicy
def test_assignment():
    p=AssignmentPolicy(["name","role"],guarded=["role"])
    assert p.allows("name")
    assert not p.allows("role")
    assert p.filter({"name":"A"})=={"name":"A"}
    assert p.filter({"name":"A","role":"admin"},strict=False)=={"name":"A"}
    with pytest.raises(ValueError): p.filter({"role":"admin"})
