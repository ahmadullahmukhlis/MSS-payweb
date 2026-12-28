from xml.etree import ElementTree as ET
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pyweb.http_xml_intake import XmlLimits, parse_xml, xml_dependency, xml_response


def test_unicode_and_namespaces():
    root = parse_xml('<r xmlns="urn:test"><v>کابل</v></r>'.encode())
    assert root.find("{urn:test}v").text == "کابل"


@pytest.mark.parametrize("raw", [
    b"<!DOCTYPE r [<!ENTITY a 'secret'>]><r>&a;</r>",
    b"<!DOCTYPE r SYSTEM 'file:///private'><r/>",
    b"<r><broken></r>", b"<r>\xff</r>", b"<r>\x00</r>",
    b'<?xml version="1.0" encoding="ISO-8859-1"?><r/>',
])
def test_reject_invalid(raw):
    with pytest.raises(ValueError):
        parse_xml(raw)


@pytest.mark.parametrize("raw,limits", [
    (b"<a><b/></a>", XmlLimits(max_depth=1)),
    (b"<a><b/></a>", XmlLimits(max_elements=1)),
    (b'<a x="1" y="2"/>', XmlLimits(max_attributes=1)),
    (b"<a/>", XmlLimits(max_bytes=3)),
])
def test_budgets(raw, limits):
    with pytest.raises(ValueError):
        parse_xml(raw, limits)


def test_integration():
    app = FastAPI()

    @app.post("/")
    def endpoint(root=Depends(xml_dependency(XmlLimits(max_bytes=32)))):
        return xml_response(root)

    with TestClient(app) as client:
        r = client.post("/", content=b"<r>ok</r>", headers={"Content-Type":"application/xml"})
        assert r.status_code == 200 and ET.fromstring(r.content).text == "ok"
        assert r.headers["cache-control"] == "no-store"
        assert client.post("/", content=b"<r/>").status_code == 415
        assert client.post("/", content=b"<r>" + b"x"*40 + b"</r>",
                           headers={"Content-Type":"application/xml"}).status_code == 413


def test_output_cycle_rejected():
    node = ET.Element("a")
    node.append(node)
    with pytest.raises(ValueError):
        xml_response(node)


@pytest.mark.parametrize("raw", [
    b'\xef\xbb\xbf<!DOCTYPE r><r/>',
    b'<?xml version="1.0"?>\n<!DOCTYPE r><r/>',
    b'<!DOCTYPE r [<!ENTITY % ext SYSTEM "file:///private">%ext;]><r/>',
])
def test_reject_dtd_even_without_expanded_entities(raw):
    with pytest.raises(ValueError):
        parse_xml(raw)


def test_predefined_entities_remain_supported():
    assert parse_xml(b"<r>&amp;&lt;&gt;</r>").text == "&<>"
