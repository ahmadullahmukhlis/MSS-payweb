import io
import pytest
from email.message import EmailMessage
from pyweb.mail_attachment_budget import *
def test_budget():
    with pytest.raises(ValueError):attachment_stream_budget(-1)
def test_chunks():assert list(attachment_stream_chunks(io.BytesIO(b"abc"),chunk_size=2))==[b"ab",b"c"]
def test_read():
    with pytest.raises(ValueError):attachment_read_stream(io.BytesIO(b"ab"),maximum=1)
def test_from():assert attachment_from_stream("a",io.BytesIO(b"a")).content==b"a"
def test_verified():
    with pytest.raises(ValueError):attachment_verified_stream("a",io.BytesIO(b"a"),"0"*64)
def test_batch():
    with pytest.raises(ValueError):attachment_stream_batch([("a",io.BytesIO(b"ab"),"text/plain")],maximum=1)
def test_details():assert attachment_manifest_details([Attachment("a",b"a")])["a"]["bytes"]==1
def test_require():
    with pytest.raises(ValueError):attachment_require_manifest_details([Attachment("a",b"a")],{})
def test_attach():
    m=EmailMessage();a=[Attachment("a",b"a")];attach_verified_manifest(m,a,attachment_manifest_details(a));assert attachment_names(m)==("a",)
def test_attach_stream():
    m=EmailMessage();attach_stream_batch(m,[("a",io.BytesIO(b"a"),"text/plain")]);assert attachment_names(m)==("a",)
