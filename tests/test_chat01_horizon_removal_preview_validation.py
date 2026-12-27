import pytest
from pyweb.horizon_failed_job_removal import validate_removal_rows
@pytest.mark.parametrize("changes",[{"name":"bad\n"},{"available":2**63},{"attempts":2**63}])
def test_invalid(changes):
    with pytest.raises(ValueError):validate_removal_rows([{**{"id":1,"name":"job","attempts":1,"available":1},**changes}])
