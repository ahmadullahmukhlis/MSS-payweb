from io import BytesIO
from email.message import EmailMessage
import pytest
from pyweb.mail_attachment_budget import Attachment,attach_unique,attach_stream_batch,attachment_stream_batch,attachment_read_stream,attachment_names

class Reader(BytesIO):
    def __init__(self,data):
        super().__init__(data)
        self.requests=[]
    def read(self,n):
        self.requests.append(n)
        return super().read(min(n,2))

def test_all_stream_metadata_validated_before_reads():
    reader=Reader(b"abc")
    for entries in ([("a",reader,"text/plain"),("a",reader,"text/plain")],
                    [("a",reader,"text/plain"),("../bad",reader,"text/plain")],
                    [("a",reader,"text/plain"),("b",None,"text/plain")]):
        with pytest.raises(ValueError):attachment_stream_batch(entries)
        assert reader.requests==[]

def test_budget_uses_at_most_one_over_limit_probe():
    reader=Reader(b"abc")
    with pytest.raises(ValueError):attachment_read_stream(reader,maximum=2)
    assert reader.requests==[3,1]
    assert reader.tell()==3
    assert attachment_read_stream(Reader(b"abc"),maximum=3)==b"abc"
    assert attachment_read_stream(Reader(b""),maximum=0)==b""

def test_existing_name_collision_and_rollback():
    message=EmailMessage()
    message.set_content("hello")
    attach_unique(message,[Attachment("existing",b"x")])
    reader=Reader(b"abcd")
    with pytest.raises(ValueError):attach_stream_batch(message,[("existing",reader,"text/plain")])
    assert not reader.requests
    with pytest.raises(ValueError):attach_stream_batch(message,[("new",reader,"text/plain")],maximum=3)
    assert attachment_names(message)==("existing",)

def test_count_limit_before_reads():
    reader=Reader(b"x")
    with pytest.raises(ValueError):
        attachment_stream_batch(((str(i),reader,"text/plain") for i in range(100)),count_limit=2)
    assert reader.requests==[]
