from io import StringIO
import pytest
from pyweb.prompts import Prompts, PromptUnavailable, PromptCancelled
from pyweb.cli_project_wizard import professional_wizard

def setup(raw,interactive=True):
    out=StringIO()
    return Prompts(input_stream=StringIO(raw),output_stream=out,interactive=interactive),out

def test_angular_install_confirmation():
    prompts,out=setup("example\n2\nyes\nyes\n")
    calls=[]
    result=professional_wizard(prompts,lambda *args:calls.append(args) or "created",("html","angular"),color_mode=False)
    assert result=="created"
    assert calls==[("example","angular",True)]
    assert "Step 3 of 3" in out.getvalue()
    assert "TypeScript frontend" in out.getvalue()

def test_decline_no_creation():
    prompts,out=setup("example\n\nno\n")
    assert professional_wizard(prompts,lambda *args:pytest.fail("must not create"),("html","api")) is None

def test_no_interactive():
    prompts,out=setup("",False)
    with pytest.raises(PromptUnavailable):
        professional_wizard(prompts,lambda *args:None,("html",))

def test_eof():
    prompts,out=setup("")
    with pytest.raises(PromptCancelled):
        professional_wizard(prompts,lambda *args:None,("html",))

def test_backend_no_npm_prompt():
    prompts,out=setup("example\n2\nyes\n")
    assert professional_wizard(prompts,lambda *args:args,("html","api"))==("example","api",False)
    assert "Install npm dependencies now" not in out.getvalue()
