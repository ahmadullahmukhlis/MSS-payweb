import pytest
from pyweb.mail_recipient_batch_plan import recipient_batches
def test_batches():
    assert recipient_batches([])==()
    assert recipient_batches(["a@example.org","b@example.org"],size=1)==(("a@example.org",),("b@example.org",))
    assert recipient_batches(["a@example.org","a@EXAMPLE.org"])==(("a@example.org",),)
    with pytest.raises(ValueError): recipient_batches(["a@example.org"],size=0)
    with pytest.raises(ValueError): recipient_batches(["a@example.org","b@example.org"],maximum=1)
    with pytest.raises(ValueError): recipient_batches(["a@example.org\nBcc:b@example.org"])
