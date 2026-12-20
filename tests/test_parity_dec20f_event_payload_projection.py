from itertools import repeat
import pytest
from pyweb.event_payload_projection import project_payload

def test_projection_inventory():
    data={"id":1,"private":"secret"}
    assert project_payload(data,["id"],required=["id"])=={"id":1}
    with pytest.raises(ValueError):project_payload(data,repeat("id"))
    with pytest.raises(ValueError):project_payload(data,["id"],required=["private"])
