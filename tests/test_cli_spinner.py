from io import StringIO
import pytest
from pyweb.console import Command
from pyweb.cli_spinner import Spinner

def test_plain_success():
    out=StringIO()
    with Command().spinner("Import",stream=out,color_mode=False):pass
    assert out.getvalue()=="Import ...\nDONE  Import\n"

def test_failure_preserves_exception():
    out=StringIO()
    with pytest.raises(RuntimeError,match="original"):
        with Spinner("Import",stream=out,color_mode=False):
            raise RuntimeError("original")
    assert "FAILED  Import" in out.getvalue()

def test_terminal_cleanup():
    class Terminal(StringIO):
        def isatty(self):return True
    out=Terminal()
    spinner=Spinner("Import",stream=out,color_mode=True)
    with spinner:
        thread=spinner.thread
        assert thread.is_alive()
        with pytest.raises(RuntimeError):spinner.__enter__()
    assert not thread.is_alive()
    assert spinner.thread is None
    assert out.getvalue().endswith("\n")

@pytest.mark.parametrize("interval",[0,-1,float("nan"),3,True])
def test_invalid_interval(interval):
    with pytest.raises(ValueError):Spinner("Import",interval=interval)

def test_redirected_forced_color_no_animation():
    spinner=Spinner("Import",stream=StringIO(),color_mode=True)
    with spinner:assert spinner.thread is None
