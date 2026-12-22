import pytest
from pyweb.ai_chat_turn_history_window import *
R=[{"role":"system","content":"s"},{"role":"user","content":"a"},{"role":"assistant","content":"b"},{"role":"user","content":"c"}]
def test_count():assert history_token_count(R[0],len,overhead=1)==2
def test_inventory():assert history_token_inventory(R,len)["turns"]==(2,1)
def test_window():assert history_token_window(R,len,max_tokens=2)==[R[0],R[-1]]
def test_report():assert history_token_report(R,len,max_tokens=2)["dropped_messages"]==2
def test_completion():assert history_completion_tokens(R,len,max_tokens=3,reserve_output=1)==[R[0],R[-1]]
def test_full():
    with pytest.raises(ValueError):history_token_require_full(R,len,max_tokens=2)
def test_sizes():assert history_token_turn_sizes(R,len)==(2,1)
def test_budget():assert not history_token_budget_check(R,len,max_tokens=2)
def test_append():assert history_token_append_user(R[:-1],"c",len,max_tokens=2)==[R[0],R[-1]]
def test_service():assert history_token_service(len,max_tokens=2)(R)["retained_tokens"]==2
