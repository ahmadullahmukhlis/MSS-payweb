from pyweb.mail_recipient_batch_plan import recipient_batches
import pytest

def test_exclusions():
    assert recipient_batches(["a@example.org","b@example.org"],exclude=["a@EXAMPLE.ORG"])==(("b@example.org",),)
    with pytest.raises(ValueError):recipient_batches(["a@example.org"],exclude="a@example.org")
