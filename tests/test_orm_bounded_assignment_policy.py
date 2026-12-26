from itertools import repeat
import pytest
from pyweb.orm_mass_assignment_policy import AssignmentPolicy

def test_policy_limits_and_precedence():
    policy=AssignmentPolicy(iter(["name","role"]),guarded=iter(["role"]))
    assert policy.filter({"name":"MSS"})=={"name":"MSS"}
    assert not policy.allows("role")
    with pytest.raises(ValueError):AssignmentPolicy(repeat("name"))
    with pytest.raises(ValueError):AssignmentPolicy([],guarded=repeat("role"))
    with pytest.raises(TypeError):AssignmentPolicy(b"name")
    with pytest.raises(ValueError):AssignmentPolicy([["name"]])
