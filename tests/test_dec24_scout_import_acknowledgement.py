import pytest
from pyweb.scout_import import ModelImport,wait_task
from pyweb.scout_import_checkpoint import import_checkpoint,import_report,checkpoint_verify

class Engine:
    def __init__(self,states):
        self.states=iter(states)
        self.calls=[]
    def task(self,uid):
        self.calls.append(uid)
        return next(self.states)

class Importer(ModelImport):
    def __init__(self,engine):
        self.engine=engine
    def batch(self,principal,*,after,limit):
        return {"task":1,"count":1,"next_after":None}

def test_default_waiter_acknowledges_checkpoint():
    engine=Engine(["succeeded"])
    result=import_checkpoint(Importer(engine),"u",require_ack=True)
    assert result=={"indexed":1,"next_after":None,"finished":True,"task":1}
    assert engine.calls==[1]

def test_default_report_finishes():
    assert import_report(Importer(Engine(["succeeded"])),"u")["finished"]

def test_failure_never_acknowledged():
    with pytest.raises(RuntimeError):
        import_checkpoint(Importer(Engine(["failed"])),"u",require_ack=True)

def test_regressing_clock_rejected():
    values=iter([10,11,10.5])
    with pytest.raises(ValueError,match="clock"):
        wait_task(Engine(["processing","processing"]),1,clock=lambda:next(values),sleep=lambda _:None)

def test_digest_nonascii_is_false():
    assert not checkpoint_verify({"indexed":0,"next_after":None,"finished":True,"task":None},"é"*64)
