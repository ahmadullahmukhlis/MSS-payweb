import pytest
from pyweb.ai_provider_budget_wrapper import BudgetedProvider,BudgetExceeded

def test_budget():
    class Provider:
        def complete(self,messages):return "ok"
    wrapper=BudgetedProvider(Provider(),max_calls=1)
    assert wrapper.complete([])=="ok"
    with pytest.raises(BudgetExceeded):wrapper.complete([])
    assert wrapper.calls==1
    small=BudgetedProvider(Provider(),max_output_bytes=1)
    with pytest.raises(BudgetExceeded):small.complete([])
    assert small.output_bytes==2
