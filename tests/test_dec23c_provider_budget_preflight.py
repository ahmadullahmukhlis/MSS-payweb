from pyweb.ai_provider_budget_wrapper import *
class Provider:
    def complete(self,messages): return "ok"
def provider(): return BudgetedProvider(Provider(),max_calls=3,max_input_bytes=100,max_output_bytes=10)

def test_provider_budget_snapshot():
    assert provider_budget_snapshot(provider())["calls"]==0

def test_provider_budget_remaining():
    assert provider_budget_remaining(provider())=={"calls":3,"input_bytes":100,"output_bytes":10}

def test_provider_message_bytes():
    assert provider_message_bytes([])==2

def test_provider_budget_can_complete():
    assert provider_budget_can_complete(provider(),[])

def test_provider_budget_require():
    assert provider_budget_require(provider(),[])["calls"]==3

def test_provider_complete_checked():
    assert provider_complete_checked(provider(),[])=="ok"

def test_provider_complete_authorized():
    assert provider_complete_authorized(provider(),[],actor="u",authorize=lambda a:True)=="ok"

def test_provider_batch_preflight():
    assert provider_batch_preflight(provider(),[[],[]])==([],[])

def test_provider_complete_batch():
    assert provider_complete_batch(provider(),[[],[]])==("ok","ok")

def test_provider_budget_report():
    assert not provider_budget_report(provider())["exhausted"]
