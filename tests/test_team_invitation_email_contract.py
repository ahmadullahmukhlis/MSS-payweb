import pytest
from pyweb.teams import Teams

@pytest.mark.parametrize("address",[" @ ","one@@example.test","user@example","a b@example.test","a\x00@example.test","x"*250+"@example.test"])
def test_invalid_addresses_rejected_before_database_access(address):
    teams=Teams(None)
    with pytest.raises(ValueError,match="Invalid email"):
        teams.invite(1,1,address)
