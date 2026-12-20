from io import StringIO
import pytest
from pyweb.console import Command
from pyweb.prompts import Prompts, PromptCancelled
from pyweb.cli_components import panel, message

def test_messages():
    out=StringIO()
    cmd=Command()
    cmd.success("Saved",stream=out,color_mode=False)
    cmd.warning("Check input",stream=out,color_mode=False)
    assert out.getvalue()=="SUCCESS  Saved\nWARNING  Check input\n"

def test_panel_wraps_and_sanitizes():
    out=StringIO()
    panel("Report","a"*80+"\x1b",stream=out,width=30,color_mode=False)
    assert all(len(line)==30 for line in out.getvalue().splitlines())
    assert "\x1b" not in out.getvalue()

def test_table():
    out=StringIO()
    Command().table(("Name","Count"),[("Products",5)],stream=out,width=40)
    assert "Products" in out.getvalue()
    assert "Count" in out.getvalue()

def test_confirm():
    cmd=Command()
    assert cmd.confirm("Continue",prompts=Prompts(input_stream=StringIO("yes\n"),output_stream=StringIO(),interactive=True))
    assert not cmd.confirm("Continue",default=True,prompts=Prompts(input_stream=StringIO(""),output_stream=StringIO(),interactive=False))

def test_cancel():
    with pytest.raises(PromptCancelled):
        Command().confirm("Continue",prompts=Prompts(input_stream=StringIO(""),output_stream=StringIO(),interactive=True))

def test_invalid_level():
    with pytest.raises(ValueError):message("test",level="unknown")
