from email.message import EmailMessage
import pytest
from pyweb.mail_memory_transport import MemoryTransport,fake_assert_matching_count,fake_assert_any_matching,fake_assert_none_matching,fake_assert_all_matching

def test_fake_assertions():
    transport=MemoryTransport()
    for subject in ("first","second"):
        message=EmailMessage()
        message["Subject"]=subject
        message.set_content("hello")
        transport.send(message)
    predicate=lambda m:str(m["Subject"])=="first"
    assert len(fake_assert_matching_count(transport,predicate,1))==1
    assert len(fake_assert_any_matching(transport,predicate))==1
    assert fake_assert_none_matching(transport,lambda m:False)==()
    assert len(fake_assert_all_matching(transport,lambda m:True))==2
    with pytest.raises(AssertionError):fake_assert_all_matching(transport,predicate)
    with pytest.raises(TypeError):fake_assert_any_matching(transport,lambda m:1)
    with pytest.raises(AssertionError):fake_assert_all_matching(MemoryTransport(),lambda m:True)
