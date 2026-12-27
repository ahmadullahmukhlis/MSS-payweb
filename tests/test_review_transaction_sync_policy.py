import pytest
from pyweb.paddle_transactions import Transactions

def test_async_transaction_policy():
    async def policy(*args):return True
    service=object.__new__(Transactions)
    service.authorize=policy
    with pytest.raises(TypeError):service._permit("actor","ctm_"+"a"*26,"read")
