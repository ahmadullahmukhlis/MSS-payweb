import pytest
from pyweb.pennant import Features
from pyweb.pennant_conditional import compare_assignment

def test_async_authorization_rejected():
    features=object.__new__(Features)
    features.definitions={"checkout":object()}
    async def authorize(*args):return True
    with pytest.raises(TypeError):
        compare_assignment(features,"admin","checkout","user",expected=False,enabled=True,authorize=authorize)
