"""Public Atom 1.0 feeds. Entry summaries are plain text, never raw HTML."""
from dataclasses import dataclass
from datetime import datetime,timezone
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from itertools import islice
import re
NS="http://www.w3.org/2005/Atom"
def atom_text(value,*,maximum=4096):
    if type(maximum) is not int or not 1<=maximum<=65536 or not isinstance(value,str) or not value.strip() or len(value.encode("utf-8"))>maximum or any(not (c in "\t\n\r" or 32<=ord(c)<=55295 or 57344<=ord(c)<=65533 or 65536<=ord(c)<=1114111) for c in value): raise ValueError("Invalid feed text")
    return value
def atom_url(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or not value.isascii() or any(ord(c)<=32 or ord(c)==127 for c in value) or "\\" in value: raise ValueError("Invalid feed URL")
    p=urlsplit(value)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.fragment or p.port==0: raise ValueError("HTTPS URL required")
    return value
def atom_timestamp(value):
    if not isinstance(value,datetime) or value.utcoffset() is None: raise ValueError("Aware datetime required")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
@dataclass(frozen=True)
class AtomEntry:
    id:str
    title:str
    url:str
    updated:datetime
    summary:str
def atom_entry(entry):
    if not isinstance(entry,AtomEntry): raise TypeError("Expected AtomEntry")
    return {"id":atom_url(entry.id),"title":atom_text(entry.title),"url":atom_url(entry.url),"updated":atom_timestamp(entry.updated),"summary":atom_text(entry.summary,maximum=65536)}
def atom_inventory(entries,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid entry budget")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many entries")
    normalized=tuple(atom_entry(e) for e in rows)
    if len({r["id"] for r in normalized})!=len(rows): raise ValueError("Duplicate entry ID")
    return normalized
def atom_feed_metadata(id,title,updated,author,self_url,home_url):
    return {"id":atom_url(id),"title":atom_text(title),"updated":atom_timestamp(updated),"author":atom_text(author),"self_url":atom_url(self_url),"home_url":atom_url(home_url)}
def atom_entry_element(parent,row):
    node=ET.SubElement(parent,"entry")
    for key in ("id","title","updated"): ET.SubElement(node,key).text=row[key]
    ET.SubElement(node,"link",href=row["url"],rel="alternate")
    ET.SubElement(node,"summary",type="text").text=row["summary"]
    return node
def atom_xml(entries,*,id,title,updated,author,self_url,home_url,maximum=1000,max_bytes=4194304):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError("Invalid feed byte limit")
    info=atom_feed_metadata(id,title,updated,author,self_url,home_url)
    rows=atom_inventory(entries,maximum=maximum)
    root=ET.Element("feed",xmlns=NS)
    for key in ("id","title","updated"): ET.SubElement(root,key).text=info[key]
    ET.SubElement(ET.SubElement(root,"author"),"name").text=info["author"]
    ET.SubElement(root,"link",href=info["self_url"],rel="self",type="application/atom+xml")
    ET.SubElement(root,"link",href=info["home_url"],rel="alternate")
    for row in rows: atom_entry_element(root,row)
    raw=ET.tostring(root,encoding="utf-8",xml_declaration=True)
    if len(raw)>max_bytes: raise ValueError("Feed exceeds byte budget")
    return raw
def atom_response(entries,*,confirmed_public=False,**metadata):
    from starlette.responses import Response
    if confirmed_public is not True: raise PermissionError("Explicit public feed required")
    return Response(atom_xml(entries,**metadata),media_type="application/atom+xml",headers={"Cache-Control":"public, max-age=300"})
def atom_router(load,metadata,*,path="/feed.xml"):
    from fastapi import APIRouter
    if not callable(load) or not isinstance(metadata,dict) or not isinstance(path,str) or not re.fullmatch(r"/[A-Za-z0-9_/-]+\.xml",path): raise ValueError("Invalid feed route")
    config=dict(metadata)
    router=APIRouter()
    @router.get(path,include_in_schema=False)
    def render(): return atom_response(load(),confirmed_public=True,**config)
    return router
