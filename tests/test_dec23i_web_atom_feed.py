from datetime import datetime,timezone
from xml.etree import ElementTree as ET
import pytest
from pyweb.web_atom_feed import *
NOW=datetime(2026,1,1,tzinfo=timezone.utc)
ENTRY=AtomEntry("https://example.com/1","Title","https://example.com/1",NOW,"<b>Plain text</b>")
META=dict(id="https://example.com/feed.xml",title="Updates",updated=NOW,author="MSS",self_url="https://example.com/feed.xml",home_url="https://example.com/")
def test_text():
    with pytest.raises(ValueError): atom_text("a\x00")
def test_url():
    with pytest.raises(ValueError): atom_url("https://u:p@example.com/")
def test_time():
    assert atom_timestamp(NOW)=="2026-01-01T00:00:00Z"
def test_entry():
    assert atom_entry(ENTRY)["title"]=="Title"
def test_inventory():
    with pytest.raises(ValueError): atom_inventory([ENTRY,ENTRY])
def test_metadata():
    assert atom_feed_metadata(**META)["author"]=="MSS"
def test_element():
    root=ET.Element("feed");atom_entry_element(root,atom_entry(ENTRY))
    assert root.find("entry/summary").text==ENTRY.summary
def test_xml():
    root=ET.fromstring(atom_xml([ENTRY],**META))
    assert root.find(".//{"+NS+"}summary").text==ENTRY.summary
def test_response():
    with pytest.raises(PermissionError): atom_response([ENTRY],**META)
    assert atom_response([ENTRY],confirmed_public=True,**META).status_code==200
def test_router():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI();app.include_router(atom_router(lambda:[ENTRY],META))
    assert TestClient(app).get("/feed.xml").status_code==200
