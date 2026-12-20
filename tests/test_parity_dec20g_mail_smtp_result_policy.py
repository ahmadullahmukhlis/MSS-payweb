from pyweb.mail_smtp_result_policy import recipient_outcomes
import pytest

def test_recipient_outcomes():
    result=recipient_outcomes({"a@example.org":250,"b@example.org":450,"c@example.org":550})
    assert result=={"accepted":("a@example.org",),"retry":("b@example.org",),"failed":("c@example.org",),"intermediate":()}
    with pytest.raises(ValueError):recipient_outcomes({"a@example.org":99})
