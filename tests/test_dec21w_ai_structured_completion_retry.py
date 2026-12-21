import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_structured_completion_retry import *
class Schema(BaseModel):
    model_config=ConfigDict(extra="forbid")
    x:int
class Provider:
    def __init__(self,rows):self.rows=iter(rows)
    def complete(self,messages):return next(self.rows)
M=[{"role":"user","content":"x"}]
def test_policy():
    with pytest.raises(ValueError):structured_retry_policy(attempts=6)
def test_messages():assert structured_retry_messages(M,Schema,structured_retry_policy())[0]["role"]=="system"
def test_bytes():assert structured_attempt_bytes("é")==2
def test_report():assert structured_attempt_report(1,3,False)["accepted"] is False
def test_checked():
    result=structured_retry_checked(Provider(["bad",'{"x":1}']),M,Schema)
    assert result["value"].x==1 and len(result["attempts"])==2
def test_result():assert structured_retry_result(Provider(['{"x":1}']),M,Schema).x==1
def test_summary():assert structured_retry_summary({"attempts":[structured_attempt_report(1,5,True)]})["bytes"]==5
def test_batch():assert len(structured_retry_batch(Provider(['{"x":1}']),[M],Schema))==1
def test_remaining():assert structured_retry_budget_remaining({"attempts":[structured_attempt_report(1,5,True)]},structured_retry_policy())["attempts"]==1
def test_provider():assert structured_retry_provider(Provider(['{"x":1}']),Schema)(M).x==1
