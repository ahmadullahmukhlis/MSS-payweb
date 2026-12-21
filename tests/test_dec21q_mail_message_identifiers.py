import pytest
from email.message import EmailMessage
from pyweb import mail_message_identifiers as m
A="<abc@example.com>"; B="<def@example.com>"
def test_parse():
    assert m.parse_message_id("<abc@EXAMPLE.COM>")==("abc","example.com")
    with pytest.raises(ValueError): m.parse_message_id("<a..b@example.com>")
def test_canonical(): assert m.canonical_message_id("<abc@EXAMPLE.COM>")==A
def test_domain(): assert m.message_id_domain(A)=="example.com"
def test_match(): assert m.message_id_matches(A,"<abc@EXAMPLE.COM>") and not m.message_id_matches(A,"<ABC@example.com>")
def test_reference_ids(): assert m.reference_ids(A+" "+A+" "+B)==(A,B)
def test_header(): assert m.references_header([A,A,B])==A+" "+B
def test_append(): assert m.append_reference(A,B)==A+" "+B
def test_read():
    msg=EmailMessage();msg["Message-ID"]=A;assert m.read_message_id(msg)==A
def test_read_references():
    msg=EmailMessage();msg["References"]=A+" "+B;assert m.read_references(msg)==(A,B)
def test_reply():
    parent=EmailMessage();parent["Message-ID"]=B;parent["References"]=A
    reply=EmailMessage();m.apply_reply_headers(reply,parent)
    assert str(reply["In-Reply-To"])==B and str(reply["References"])==A+" "+B
