import pytest
from pydantic import ValidationError
from pyweb.agent_kit import Question

def test_invalid_unicode_question():
    with pytest.raises(ValidationError):
        Question(question="bad\ud800")

def test_multilingual_question():
    assert Question(question="سلام").question=="سلام"
