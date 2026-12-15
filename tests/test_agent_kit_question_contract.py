import pytest
from pydantic import ValidationError
from pyweb.agent_kit import Question

@pytest.mark.parametrize("value",["","   ","\n\t",123,["text"],"x"*2001])
def test_invalid_agent_question(value):
    with pytest.raises(ValidationError):
        Question.model_validate({"question":value})

def test_question_preserves_original_text():
    assert Question.model_validate({"question":"  valid question "}).question=="  valid question "
    with pytest.raises(ValidationError):
        Question.model_validate({"question":"valid","owner":"other"})
