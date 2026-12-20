from io import StringIO
import sys
import pytest
from pyweb.cli_test_summary import run_tests

@pytest.mark.parametrize("code,label",[(0,"Passed"),(1,"Tests failed"),(2,"Interrupted"),(3,"Internal error"),(4,"Usage error"),(5,"No tests collected"),(-15,"Terminated")])
def test_summary(code,label):
    stream=StringIO()
    times=iter([1.0,1.25])
    assert run_tests(stream=stream,runner=lambda command:code,clock=lambda:next(times),color_mode=False)==code
    assert label in stream.getvalue()
    assert "250 ms" in stream.getvalue()
    assert "\x1b[" not in stream.getvalue()

def test_passthrough():
    calls=[]
    stream=StringIO()
    assert run_tests(["-q","tests/test_example.py"],summary=False,stream=stream,runner=lambda command:calls.append(command) or 1)==1
    assert calls==[[sys.executable,"-m","pytest","-q","tests/test_example.py"]]
    assert stream.getvalue()==""

def test_cli_summary(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    import pyweb.cli_test_summary as module
    monkeypatch.chdir(tmp_path)
    calls=[]
    monkeypatch.setattr(module.subprocess,"call",lambda cmd:calls.append(cmd) or 0)
    assert main(["test:run","--summary","--","-q"])==0
    assert calls[0][-1]=="-q"
    assert "Passed" in capsys.readouterr().out
