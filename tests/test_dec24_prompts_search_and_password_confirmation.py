import io
import pytest
from pyweb.prompts import Prompts,PromptCancelled,PromptUnavailable

def prompt(data="",**options):
    out=io.StringIO()
    return Prompts(input_stream=io.StringIO(data),output_stream=out,**options),out

def test_search_retry_and_casefold():
    p,out=prompt("missing\napp\n2\n",interactive=True)
    assert p.search("Choose",{"a":"Apple","b":"Application","c":"Other"})=="b"
    assert "No matching options" in out.getvalue()
    assert "Other" not in out.getvalue()

def test_search_requires_refinement():
    p,out=prompt("\nBanana\n1\n",interactive=True)
    assert p.search("Fruit",{"a":"Apple","b":"Banana"},max_results=1)=="b"
    assert "Refine the search" in out.getvalue()

def test_search_noninteractive():
    p,_=prompt("unread",interactive=False)
    assert p.search("Choice",{"a":"Alpha"},default="a")=="a"
    with pytest.raises(PromptUnavailable):p.search("Choice",{"a":"Alpha"})
    assert p.input.tell()==0

def test_confirmation_no_secret_output():
    values=iter(["abcdefgh","different","valid-pass","valid-pass"])
    p,out=prompt(interactive=True,secret_reader=lambda *a,**k:next(values))
    assert p.confirmed_password("Password")=="valid-pass"
    assert "valid-pass" not in out.getvalue()
    assert "Passwords do not match" in out.getvalue()

def test_async_validation_rejected():
    async def validate(value):return True
    p,_=prompt("hello\n",interactive=True)
    with pytest.raises(TypeError):p.text("Name",validate=validate)
