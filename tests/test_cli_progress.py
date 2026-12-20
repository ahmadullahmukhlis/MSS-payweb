from io import StringIO
import pytest
from pyweb.console import Command
from pyweb.cli_progress import Progress, status

def test_progress_plain():
    stream=StringIO()
    with Command().progress(3,label="Import",stream=stream) as bar:
        assert bar.advance()==1
        assert bar.advance(2)==3
    assert "3/3 100% · Completed" in stream.getvalue()
    assert "\r" not in stream.getvalue()

def test_failure_and_bounds():
    stream=StringIO()
    with pytest.raises(ValueError):
        with Progress(1,stream=stream) as bar:
            bar.advance(2)
    assert "Failed" in stream.getvalue()
    assert "Completed" not in stream.getvalue()

def test_incomplete():
    stream=StringIO()
    with Progress(2,stream=stream) as bar:bar.advance()
    assert "Incomplete" in stream.getvalue()

def test_status():
    stream=StringIO()
    with Command().status("Import",stream=stream,color_mode=False):pass
    assert "DONE  Import" in stream.getvalue()
    with pytest.raises(RuntimeError):
        with status("Export",stream=stream,color_mode=False):raise RuntimeError()
    assert "FAILED  Export" in stream.getvalue()

def test_terminal():
    class Terminal(StringIO):
        def isatty(self):return True
    stream=Terminal()
    with Progress(2,stream=stream) as bar:bar.advance(2)
    assert "\r" in stream.getvalue()
    assert stream.getvalue().endswith("\n")
