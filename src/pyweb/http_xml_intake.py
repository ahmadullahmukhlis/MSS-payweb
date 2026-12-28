"""Opt-in XML intake with bounded, entity-free parsing."""
from dataclasses import dataclass
from xml.etree import ElementTree as ET
from defusedxml.ElementTree import DefusedXMLParser
from defusedxml.common import DefusedXmlException
from fastapi import HTTPException, Request
from starlette.responses import Response
from .http_request_size_limit import read_checked_body


@dataclass(frozen=True)
class XmlLimits:
    max_bytes: int = 262144
    max_depth: int = 32
    max_elements: int = 5000
    max_attributes: int = 32
    max_chunks: int = 4096

    def __post_init__(self):
        for value, upper in ((self.max_bytes, 4194304), (self.max_depth, 128),
                             (self.max_elements, 100000), (self.max_attributes, 256),
                             (self.max_chunks, 65536)):
            if type(value) is not int or not 1 <= value <= upper:
                raise ValueError("Invalid XML limit")


class _Target(ET.TreeBuilder):
    def __init__(self, limits):
        super().__init__()
        self.limits = limits
        self.depth = self.count = 0

    def start(self, tag, attrs):
        self.depth += 1
        self.count += 1
        if (self.depth > self.limits.max_depth or self.count > self.limits.max_elements
                or len(attrs) > self.limits.max_attributes):
            raise ValueError("XML structure exceeds budget")
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)

    def doctype(self, name, pubid, system):
        raise ValueError("XML document types forbidden")


def parse_xml(raw, limits=XmlLimits()):
    if type(raw) is not bytes or not 1 <= len(raw) <= limits.max_bytes:
        raise ValueError("Invalid XML size")
    try:
        text = raw.decode("utf-8", errors="strict")
        if "\x00" in text:
            raise ValueError("Invalid XML character")
        import re
        declaration = re.match(r'^\ufeff?<\?xml\s+([^?]*)\?>', text)
        if declaration:
            encoding = re.search(r"""\bencoding\s*=\s*(['"])(.*?)\1""", declaration.group(1))
            if encoding and encoding.group(2).lower() != "utf-8":
                raise ValueError("Expected UTF-8")
        if "<!DOCTYPE" in text or "<!ENTITY" in text:
            raise ValueError("XML declarations forbidden")
        parser = DefusedXMLParser(target=_Target(limits), forbid_dtd=True,
                                   forbid_entities=True, forbid_external=True)
        parser.feed(text)
        return parser.close()
    except (ET.ParseError, DefusedXmlException, UnicodeError, LookupError) as exc:
        raise ValueError("Invalid XML document") from exc


def _content_type(request):
    types = request.headers.getlist("content-type")
    if len(types) != 1:
        raise HTTPException(415, "Expected XML media type")
    parts = [v.strip().lower() for v in types[0].split(";")]
    if (parts[0] not in ("application/xml", "text/xml")
            or parts[1:] not in ([], ["charset=utf-8"], ['charset="utf-8"'])):
        raise HTTPException(415, "Expected UTF-8 XML")


async def xml_request(request, limits=XmlLimits()):
    _content_type(request)
    if request.headers.getlist("content-encoding") not in ([], ["identity"]):
        raise HTTPException(415, "Unsupported content encoding")
    try:
        raw = await read_checked_body(request.scope, request.receive,
                                      max_bytes=limits.max_bytes,
                                      max_messages=limits.max_chunks)
        if raw is None:
            raise ValueError("Disconnected")
        return parse_xml(raw, limits)
    except OverflowError:
        raise HTTPException(413, "XML body too large") from None
    except ValueError:
        raise HTTPException(400, "Invalid XML body") from None


def xml_dependency(limits=XmlLimits()):
    async def dependency(request: Request):
        return await xml_request(request, limits)
    return dependency


def xml_response(element, limits=XmlLimits()):
    if not isinstance(element, ET.Element):
        raise TypeError("Expected XML element")
    stack = [(element, 1)]
    count = text_bytes = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if (depth > limits.max_depth or count > limits.max_elements
                or len(node.attrib) > limits.max_attributes
                or len(node) + len(stack) > limits.max_elements - count):
            raise ValueError("XML structure exceeds budget")
        values = [node.tag, node.text or "", node.tail or ""]
        for key, value in node.attrib.items():
            values.extend((key, value))
        for value in values:
            if not isinstance(value, str) or len(value) > limits.max_bytes:
                raise ValueError("Invalid XML text")
            text_bytes += len(value.encode("utf-8"))
            if text_bytes > limits.max_bytes:
                raise ValueError("XML text exceeds budget")
        stack.extend((child, depth + 1) for child in node)
    raw = ET.tostring(element, encoding="utf-8", xml_declaration=True)
    parse_xml(raw, limits)
    return Response(raw, media_type="application/xml", headers={
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


def xml_authorized_dependency(current_user,authorize,*,limits=XmlLimits(),seconds=10):
    """Authorize before reading XML and bound the duration of body intake."""
    import asyncio
    import math
    from inspect import isawaitable,iscoroutinefunction
    from fastapi import Depends
    from starlette.concurrency import run_in_threadpool
    if not callable(current_user) or not callable(authorize) or not isinstance(limits,XmlLimits):
        raise TypeError("Invalid XML policy")
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=120:
        raise ValueError("Invalid deadline")
    private={"Cache-Control":"no-store"}
    async def dependency(request:Request,user=Depends(current_user)):
        if user is None:raise HTTPException(403,"Forbidden",headers=private)
        if iscoroutinefunction(authorize):decision=await authorize(user,request)
        else:
            decision=await run_in_threadpool(authorize,user,request)
            if isawaitable(decision):decision=await decision
        if decision is not True:raise HTTPException(403,"Forbidden",headers=private)
        timer=asyncio.timeout(seconds)
        try:
            async with timer:return await xml_request(request,limits)
        except TimeoutError:
            if timer.expired():raise HTTPException(408,"XML intake timed out",headers=private) from None
            raise
        except HTTPException as exc:
            raise HTTPException(exc.status_code,exc.detail,headers={**(exc.headers or {}),**private}) from None
    return dependency
