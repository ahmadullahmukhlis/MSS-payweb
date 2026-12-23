from datetime import date
from xml.etree import ElementTree as ET
import pytest
from pyweb.web_sitemap import *
ORIGIN="https://example.com"
ENTRY=SitemapEntry(ORIGIN+"/a?x=1&y=2",date(2026,1,1))
def test_origin():
    assert sitemap_origin(ORIGIN)==("https","example.com",443)
def test_location():
    with pytest.raises(ValueError): sitemap_location("https://other.example/a",ORIGIN)
def test_lastmod():
    assert sitemap_lastmod(date(2026,1,1))=="2026-01-01"
def test_entry():
    assert sitemap_entry(ENTRY,ORIGIN)["lastmod"]=="2026-01-01"
def test_entries():
    with pytest.raises(ValueError): sitemap_entries([ENTRY,ENTRY],ORIGIN)
def test_xml():
    root=ET.fromstring(sitemap_xml([ENTRY],ORIGIN))
    assert root.find(".//{"+NS+"}loc").text==ENTRY.loc
def test_index():
    assert ET.fromstring(sitemap_index([ENTRY],ORIGIN)).tag.endswith("sitemapindex")
def test_partition():
    assert len(sitemap_partition([ENTRY,SitemapEntry(ORIGIN+"/b")],ORIGIN,page_size=1))==2
def test_response():
    with pytest.raises(PermissionError): sitemap_response([ENTRY],ORIGIN)
    assert sitemap_response([ENTRY],ORIGIN,confirmed_public=True).status_code==200
def test_router():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI();app.include_router(sitemap_router(lambda:[ENTRY],ORIGIN))
    assert TestClient(app).get("/sitemap.xml").status_code==200
