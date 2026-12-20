import pytest
from pyweb import ai_provider_chat_message_validation as m
class Provider:
    def complete(self,messages):return messages
    def embed(self,text):return [1]
def contract(**kw):return m.ChatContract(Provider(),**kw)

def test_message_bytes():
    assert contract().message_bytes({"role":"user","content":"é"})==2

def test_prepare_messages():
    with pytest.raises(ValueError):
        contract(max_bytes=1).prepare_messages([{"role":"user","content":"é"}])

def test_usage_report():
    assert contract(max_bytes=10).usage_report([{"role":"user","content":"abc"}])["remaining_bytes"]==7

def test_role_counts():
    assert contract().role_counts([{"role":"user","content":"x"}])=={"user":1}

def test_append_message():
    assert contract().append_message([],"user","hi")==[{"role":"user","content":"hi"}]

def test_with_system_prompt():
    assert contract().with_system_prompt([{"role":"user","content":"x"}],"policy")[0]["role"]=="system"

def test_require_user_message():
    with pytest.raises(ValueError):
        contract().require_user_message([{"role":"system","content":"x"}])

def test_last_user_message():
    assert contract().last_user_message([{"role":"user","content":"x"},{"role":"assistant","content":"y"}])=="x"

def test_with_budget():
    assert contract().with_budget(max_messages=2,max_bytes=10).max_bytes==10

def test_complete_user_chat():
    assert contract().complete_user_chat([{"role":"user","content":"x"}])[0]["content"]=="x"
