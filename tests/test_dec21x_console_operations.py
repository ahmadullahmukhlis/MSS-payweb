import pytest
from pyweb.console_operations import *
C={"echo":lambda x:x}
S=[("echo",["a"])]
def allow(*_):return True
def test_name():
    with pytest.raises(ValueError):command_name("bad name")
def test_registry():assert command_registry(C)==C
def test_args():
    with pytest.raises(ValueError):command_arguments("a")
def test_plan():assert command_plan(C,S)==(("echo",("a",)),)
def test_auth():
    with pytest.raises(PermissionError):command_authorize(None,(),allow)
def test_execute():assert command_execute(C,"echo",["a"],actor=1,authorize=allow)=="a"
def test_pipeline():
    events=[];assert command_pipeline(C,S,actor=1,authorize=allow,observe=lambda *a:events.append(a))==("a",)
    assert events==[("echo","start"),("echo","completed")]
def test_locked(monkeypatch):
    from contextlib import nullcontext
    import pyweb.console_operations as m
    monkeypatch.setattr(m,"isolated_command",lambda *a:nullcontext())
    assert command_locked_pipeline(None,"echo",C,S,actor=1,authorize=allow)==("a",)
def test_dry():assert command_dry_run(C,S,actor=1,authorize=allow)["argument_counts"]==(1,)
def test_guard():assert command_guard(C,allow)(1,"echo",["a"])=="a"
