from dataclasses import replace
import pytest
from pyweb.contact_vcard_export import Contact, export_contacts, contact_response

C = Contact("Jane Doe", "contact-1", family="Doe", given="Jane")


def test_name():
    assert b"N:Doe;Jane;;;\r\n" in export_contacts([C])


def test_organization():
    assert b"ORG:Example\r\nTITLE:Engineer\r\n" in export_contacts([replace(C, organization="Example", title="Engineer")])


def test_email():
    assert export_contacts([replace(C, emails=("a@example.org",)*2)]).count(b"EMAIL:") == 1


def test_phone():
    assert b"TEL;VALUE=text:+12345" in export_contacts([replace(C, phones=("+12345",))])


def test_note():
    assert b"NOTE:a\\nb\\,c\\;d" in export_contacts([replace(C, note="a\nb,c;d")])


def test_unicode():
    data = export_contacts([replace(C, name="é"*100)])
    assert all(len(line) <= 75 for line in data.split(b"\r\n"))
    assert ("FN:"+"é"*100).encode() in data.replace(b"\r\n ", b"")


@pytest.mark.parametrize("contact", [replace(C, emails=("bad",)), replace(C, phones=("abc",)), replace(C, name=""), replace(C, note="\x00")])
def test_invalid(contact):
    with pytest.raises(ValueError):
        export_contacts([contact])


def test_duplicate():
    with pytest.raises(ValueError):
        export_contacts([C, C])


def test_limits():
    for limits in ({"max_contacts": 0}, {"max_bytes": 1}):
        with pytest.raises(ValueError):
            export_contacts([C], **limits)


def test_response():
    response = contact_response([C])
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["content-type"].startswith("text/vcard")
    assert response.body == export_contacts([C])
