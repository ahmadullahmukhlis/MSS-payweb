import pytest
from pyweb.telescope_slo import slo_validate_target,slo_require_target

def test_target_consistency():
    row={"samples":100,"good":99,"bad":1,"allowed_bad":1,"remaining_bad":0,"met":True,"success_basis_points":9900}
    assert slo_require_target(row,target_basis_points=9900)==row
    with pytest.raises(ValueError):slo_validate_target(row,target_basis_points=10000)
    with pytest.raises(ValueError):slo_validate_target({**row,"met":False},target_basis_points=9900)
    insufficient={**row,"met":None}
    assert slo_validate_target(insufficient,target_basis_points=9900,minimum_samples=101)==insufficient
    with pytest.raises(RuntimeError):slo_require_target(insufficient,target_basis_points=9900,minimum_samples=101)
