from pyweb.scheduler_callback_isolation import run_callbacks,Outcome

def test_isolation():
    calls=[]
    def fail():raise RuntimeError("private")
    result=run_callbacks({"a":fail,"b":lambda:calls.append(1)})
    assert calls==[1]
    assert result==[Outcome("a",False,"RuntimeError"),Outcome("b",True)]
