import pytest
from pyweb.web_robots_policy import *
GROUP=RobotsGroup(("*",),allow=("/public",),disallow=("/private",))
def test_agent():
    assert robots_agent("*")=="*"
    with pytest.raises(ValueError):robots_agent("a\nAllow: /")
def test_path():
    assert robots_path("/a*")=="/a*"
    with pytest.raises(ValueError):robots_path("/a#x")
def test_sitemap():
    assert robots_sitemap("https://example.com/sitemap.xml").endswith(".xml")
    with pytest.raises(ValueError):robots_sitemap("https://user@example.com/a")
def test_group():
    assert robots_group(GROUP)==GROUP
def test_groups():
    with pytest.raises(ValueError):robots_groups([])
def test_lines():
    assert robots_lines(GROUP)==("User-agent: *","Allow: /public","Disallow: /private")
def test_document():
    assert b"Sitemap: https://example.com/sitemap.xml" in robots_document([GROUP],sitemaps=["https://example.com/sitemap.xml"])
    with pytest.raises(ValueError):robots_document([GROUP],maximum=5)
def test_deny_all():
    assert robots_deny_all()==b"User-agent: *\nDisallow: /\n"
def test_response():
    assert robots_response([GROUP]).headers["content-type"].startswith("text/plain")
def test_router():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI();app.include_router(robots_router([GROUP]))
    assert TestClient(app).get("/robots.txt").content==robots_document([GROUP])
