from unittest.mock import MagicMock
from pyweb.pennant import Features,Feature
import pytest

def test_names_by_reason():
    db=MagicMock()
    db.transaction.return_value.__enter__.return_value.execute.return_value.all.return_value=[("assigned",True)]
    features=Features(db,{"assigned":Feature(),"rollout":Feature(10000),"blocked":Feature(10000,lambda p:False)})
    assert features.names_by_reason("subject",None,"assignment")==["assigned"]
    assert features.names_by_reason("subject",None,"ineligible")==["blocked"]
    assert features.names_by_reason("subject",None,"rollout")==["rollout"]
    with pytest.raises(ValueError):features.names_by_reason("subject",None,"unknown")
