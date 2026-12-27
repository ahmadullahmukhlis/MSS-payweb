import io
import pytest
from pyweb.prompts import Prompts, PromptCancelled

def test_blank_label():
    with pytest.raises(ValueError):
        Prompts(interactive=False).text(" ",default="x")

def test_reader():
    with pytest.raises(TypeError):
        Prompts(interactive=False,secret_reader=1)

def test_binary_input():
    with pytest.raises(PromptCancelled):
        Prompts(input_stream=io.BytesIO(b"x"),output_stream=io.StringIO(),interactive=True).text("Name")

def test_confirm_label():
    with pytest.raises(ValueError):
        Prompts(interactive=False).confirm(" ",default=True)

def test_search_default():
    with pytest.raises(ValueError):
        Prompts(interactive=False).search("Choose",{"a":"A"},default=[])
