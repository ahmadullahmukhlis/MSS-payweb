from io import StringIO
import pytest
from pyweb.prompt_workflows import SearchPrompts
from pyweb.prompts import PromptCancelled,PromptUnavailable


def prompt(raw="",**kwargs):
    output=StringIO()
    return SearchPrompts(input_stream=StringIO(raw),output_stream=output,interactive=True,**kwargs),output


def test_paged_selection():
    p,out=prompt("\nn\n2\n")
    choices={str(i):f"Item {i}" for i in range(25)}
    assert p.paged_search("Item",choices,page_size=10)=="11"
    assert "Page 1/3" in out.getvalue() and "Page 2/3" in out.getvalue()


def test_unicode_search_and_retry():
    p,out=prompt("missing\ns\ncafe\u0301\n1\n")
    assert p.paged_search("Item",{"a":"Café","b":"Tea"})=="a"
    assert "0 matches" in out.getvalue()


def test_cancel_and_bad_selection():
    p,_=prompt("\nq\n")
    with pytest.raises(PromptCancelled):p.paged_search("Item",{"a":"A"})
    p,_=prompt("\n9\n9\n",attempts=2)
    with pytest.raises(PromptCancelled):p.paged_search("Item",{"a":"A"})


def test_noninteractive_requires_explicit_key():
    p=SearchPrompts(input_stream=StringIO(),output_stream=StringIO(),interactive=False)
    assert p.paged_search("Item",{"a":"A"},default="a")=="a"
    with pytest.raises(PromptUnavailable):p.paged_search("Item",{"a":"A"})
    with pytest.raises(ValueError):p.paged_search("Item",{"a":"A"},default="b")


def test_limits():
    p,_=prompt()
    with pytest.raises(ValueError):p.paged_search("Item",{"a":"A"},page_size=0)
    with pytest.raises(ValueError):p.paged_search("Item",{"bad":"\x1b[2J"})
