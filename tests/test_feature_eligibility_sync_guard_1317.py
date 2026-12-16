import pytest
from unittest.mock import MagicMock
from pyweb.pennant import Features,Feature

def test_async_feature_eligibility_is_rejected():
    async def eligible(principal):return True
    db=MagicMock()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[]
    features=Features(db,{"example":Feature(10000,eligible)})
    with pytest.raises(TypeError):features.active("example","subject",None)
