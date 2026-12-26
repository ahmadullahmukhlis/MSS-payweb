"""Strict bounded parser for Link fields and application-owned relation selection."""
from dataclasses import dataclass
import re
from urllib.parse import urljoin, urlsplit

_TOKEN = re.compile(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+")
_REL = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*")


@dataclass(frozen=True)
class LinkValue:
    target: str
    parameters: tuple

    @property
    def relations(self):
        value = dict(self.parameters).get("rel", "")
        return tuple(dict.fromkeys(v.lower() for v in value.split()))


def parse_links(fields, *, max_bytes=16384, max_links=100):
    if (type(max_bytes) is not int or not 1 <= max_bytes <= 65536
            or type(max_links) is not int or not 1 <= max_links <= 1000):
        raise ValueError("Invalid Link budget")
    if not isinstance(fields, (list, tuple)) or len(fields) > 100:
        raise ValueError("Expected Link field inventory")
    if any(not isinstance(f, str) or len(f) > max_bytes or
           any(ord(c) > 126 or ord(c) == 127 or ord(c) < 32 and c != "\t" for c in f)
           for f in fields):
        raise ValueError("Invalid Link field")
    if sum(map(len, fields)) > max_bytes:
        raise ValueError("Link budget exceeded")
    links = []
    for raw in fields:
        i = 0

        def whitespace():
            nonlocal i
            while i < len(raw) and raw[i] in " \t":
                i += 1

        def token():
            nonlocal i
            match = _TOKEN.match(raw, i)
            if not match:
                raise ValueError("Expected Link token")
            i = match.end()
            return match.group()

        def parameter_value():
            nonlocal i
            if i >= len(raw) or raw[i] != '"':
                return token()
            i += 1
            result = []
            while i < len(raw):
                c = raw[i]
                i += 1
                if c == '"':
                    return "".join(result)
                if c == "\\":
                    if i >= len(raw):
                        break
                    c = raw[i]
                    i += 1
                result.append(c)
            raise ValueError("Unterminated quoted parameter")

        whitespace()
        if i == len(raw):
            raise ValueError("Empty Link field")
        while i < len(raw):
            if raw[i] != "<":
                raise ValueError("Expected Link target")
            end = raw.find(">", i + 1)
            if end < 0:
                raise ValueError("Unterminated Link target")
            target = raw[i + 1:end]
            if not target or any(c.isspace() or c in '<>"\\' for c in target):
                raise ValueError("Invalid Link target")
            i = end + 1
            params = {}
            whitespace()
            while i < len(raw) and raw[i] == ";":
                i += 1
                whitespace()
                name = token().lower()
                whitespace()
                if name in params or len(params) >= 32:
                    raise ValueError("Duplicate or excessive Link parameters")
                if i >= len(raw) or raw[i] != "=":
                    raise ValueError("Expected parameter value")
                i += 1
                whitespace()
                params[name] = parameter_value()
                whitespace()
            if "rel" in params:
                relations = params["rel"].split()
                if not relations or any(not _REL.fullmatch(r) for r in relations):
                    raise ValueError("Unsupported Link relation")
            links.append(LinkValue(target, tuple(params.items())))
            if len(links) > max_links:
                raise ValueError("Link count exceeded")
            if i == len(raw):
                break
            if raw[i] != ",":
                raise ValueError("Expected Link separator")
            i += 1
            whitespace()
            if i == len(raw):
                raise ValueError("Trailing Link separator")
    return tuple(links)


def relation_target(links, relation):
    if not isinstance(relation, str) or not _REL.fullmatch(relation):
        raise ValueError("Invalid relation")
    from itertools import islice
    rows=tuple(islice(links,1001))
    if len(rows)>1000 or any(not isinstance(link,LinkValue) for link in rows):
        raise ValueError("Invalid Link inventory")
    selected = tuple(link for link in rows if relation.lower() in link.relations)
    if any("anchor" in dict(link.parameters) for link in selected):
        raise ValueError("Unsupported Link context")
    targets = {link.target for link in selected}
    if len(targets) > 1:
        raise ValueError("Ambiguous Link relation")
    return next(iter(targets), None)


def same_origin_target(base, links, relation):
    from .http_client_origin_policy import OriginPolicy
    origin = OriginPolicy.origin(base)
    target = relation_target(links, relation)
    if target is None:
        return None
    result = urljoin(base, target)
    if OriginPolicy.origin(result) != origin or urlsplit(result).fragment:
        raise PermissionError("Cross-origin Link target denied")
    return result


def same_origin_relation_map(base,links,relations):
    """Resolve an explicit relation inventory without following any URLs."""
    from itertools import islice
    if not isinstance(relations,(list,tuple)) or not 1<=len(relations)<=100 or any(not isinstance(v,str) or not _REL.fullmatch(v) for v in relations):
        raise ValueError("Invalid relations")
    names=tuple(v.lower() for v in relations)
    if len(set(names))!=len(names):raise ValueError("Duplicate relations")
    rows=tuple(islice(links,1001))
    if len(rows)>1000 or any(not isinstance(link,LinkValue) for link in rows):
        raise ValueError("Invalid Link inventory")
    return {name:same_origin_target(base,rows,name) for name in names}
