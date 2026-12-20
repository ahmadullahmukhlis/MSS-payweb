from io import StringIO
import pytest
from pyweb.prompts import Prompts, PromptCancelled

def test_prompt_line_budget():
    p = Prompts(input_stream=StringIO("x"*4097+"\n"), output_stream=StringIO(), interactive=True)
    with pytest.raises(PromptCancelled):
        p.text("Name")
    p = Prompts(input_stream=StringIO("x"*4096+"\n"), output_stream=StringIO(), interactive=True)
    assert len(p.text("Name")) == 4096
