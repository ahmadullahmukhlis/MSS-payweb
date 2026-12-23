"""Opt-in sitemap publishing. Include only explicitly public canonical URLs."""
from dataclasses import dataclass
from datetime import date,datetime,timezone
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from itertools import islice
import re

NS="http://www.sitemaps.org/schemas/sitemap/0.9"
def sitemap_origin(url):
    if not isinstance(url,str) or not 1<=len(url)<=2048 or not url.isascii() or any(ord(c)<=32 or ord(c)==127 for c in url) or "\\" in url: raise ValueError("Invalid URL")
    p=urlsplit(url)
    if p.scheme not in ("https","http") or not p.hostname or p.username is not None or p.password is not None or p.fragment: raise ValueError("Invalid URL")
    return p.scheme,p.hostname.lower(),p.port or (443 if p.scheme=="https" else 80)
def sitemap_location(url,origin):
    if sitemap_origin(url)!=sitemap_origin(origin): raise ValueError("Cross-origin sitemap URL")
    p=urlsplit(url)
    if not p.path.startswith("/") and p.path: raise ValueError("Invalid path")
    return url
def sitemap_lastmod(value):
    if isinstance(value,datetime):
        if value.utcoffset() is None: raise ValueError("Expected aware datetime")
        return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    if type(value) is date: return value.isoformat()
    raise ValueError("Expected date or datetime")
@dataclass(frozen=True)
class SitemapEntry:
    loc:str
    lastmod:date|None=None
    changefreq:str|None=None
    priority:float|None=None
def sitemap_entry(entry,origin):
    if not isinstance(entry,SitemapEntry): raise TypeError("Expected SitemapEntry")
    result={"loc":sitemap_location(entry.loc,origin)}
    if entry.lastmod is not None: result["lastmod"]=sitemap_lastmod(entry.lastmod)
    if entry.changefreq is not None:
        if entry.changefreq not in ("always","hourly","daily","weekly","monthly","yearly","never"): raise ValueError("Invalid change frequency")
        result["changefreq"]=entry.changefreq
    if entry.priority is not None:
        if type(entry.priority) not in (int,float) or not 0<=entry.priority<=1: raise ValueError("Invalid priority")
        result["priority"]=str(entry.priority)
    return result
def sitemap_entries(entries,origin,*,maximum=50000):
    if type(maximum) is not int or not 1<=maximum<=50000: raise ValueError("Invalid entry limit")
    rows=[];seen=set()
    for entry in islice(entries,maximum+1):
        if len(rows)>=maximum: raise ValueError("Too many sitemap entries")
        row=sitemap_entry(entry,origin)
        if row["loc"] in seen: raise ValueError("Duplicate sitemap URL")
        seen.add(row["loc"]);rows.append(row)
    return tuple(rows)
def sitemap_xml(entries,origin,*,maximum=50000,max_bytes=52428800):
    if type(max_bytes) is not int or not 1<=max_bytes<=52428800: raise ValueError("Invalid byte budget")
    root=ET.Element("urlset",xmlns=NS)
    for row in sitemap_entries(entries,origin,maximum=maximum):
        node=ET.SubElement(root,"url")
        for key,value in row.items(): ET.SubElement(node,key).text=value
    raw=ET.tostring(root,encoding="utf-8",xml_declaration=True)
    if len(raw)>max_bytes: raise ValueError("Sitemap exceeds byte budget")
    return raw
def sitemap_index(entries,origin,*,maximum=50000,max_bytes=52428800):
    if type(max_bytes) is not int or not 1<=max_bytes<=52428800: raise ValueError("Invalid byte budget")
    root=ET.Element("sitemapindex",xmlns=NS)
    for row in sitemap_entries(entries,origin,maximum=maximum):
        if "priority" in row or "changefreq" in row: raise ValueError("Index accepts only location and lastmod")
        node=ET.SubElement(root,"sitemap")
        for key,value in row.items(): ET.SubElement(node,key).text=value
    raw=ET.tostring(root,encoding="utf-8",xml_declaration=True)
    if len(raw)>max_bytes: raise ValueError("Index exceeds budget")
    return raw
def sitemap_partition(entries,origin,*,page_size=1000,maximum=50000):
    if type(page_size) is not int or not 1<=page_size<=50000 or type(maximum) is not int or not 1<=maximum<=50000: raise ValueError("Invalid page size")
    rows=tuple(islice(entries,maximum+1))
    sitemap_entries(rows,origin,maximum=maximum)
    return tuple(rows[i:i+page_size] for i in range(0,len(rows),page_size))
def sitemap_response(entries,origin,*,index=False,confirmed_public=False,**limits):
    from starlette.responses import Response
    if confirmed_public is not True: raise PermissionError("Explicit public content required")
    if type(index) is not bool: raise ValueError("Invalid sitemap kind")
    raw=(sitemap_index if index else sitemap_xml)(entries,origin,**limits)
    return Response(raw,media_type="application/xml",headers={"Cache-Control":"public, max-age=300"})
def sitemap_router(load,origin,*,path="/sitemap.xml",index=False,**limits):
    from fastapi import APIRouter
    if not callable(load) or not isinstance(path,str) or not re.fullmatch(r"/[A-Za-z0-9_/-]+\.xml",path): raise ValueError("Invalid sitemap route")
    sitemap_origin(origin)
    router=APIRouter()
    @router.get(path,include_in_schema=False)
    def render():
        return sitemap_response(load(),origin,index=index,confirmed_public=True,**limits)
    return router
