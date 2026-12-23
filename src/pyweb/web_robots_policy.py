"""Generate public robots.txt. Robots directives are not access controls."""
from dataclasses import dataclass
from urllib.parse import urlsplit
import re
from itertools import islice

def robots_agent(value):
    if not isinstance(value,str) or not re.fullmatch(r"(?:\*|[A-Za-z_-]{1,128})",value):
        raise ValueError("Invalid crawler agent")
    return value

def robots_path(value):
    if not isinstance(value,str) or len(value)>2048 or not value.isascii() or any(ord(c)<33 or ord(c)>126 or c=="#" for c in value) or value and not value.startswith("/"):
        raise ValueError("Invalid crawler path")
    return value

def robots_sitemap(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or not value.isascii() or any(ord(c)<=32 or ord(c)>=127 or c=="\\" for c in value):
        raise ValueError("Invalid sitemap URL")
    p=urlsplit(value)
    if p.scheme not in ("https","http") or not p.hostname or p.username is not None or p.password is not None or p.fragment or p.port==0:
        raise ValueError("Invalid sitemap URL")
    return value

@dataclass(frozen=True)
class RobotsGroup:
    agents:tuple
    allow:tuple=()
    disallow:tuple=()

def robots_group(group):
    if not isinstance(group,RobotsGroup) or not isinstance(group.agents,tuple) or not 1<=len(group.agents)<=50 or not isinstance(group.allow,tuple) or not isinstance(group.disallow,tuple) or len(group.allow)+len(group.disallow)>500:
        raise ValueError("Invalid crawler group")
    agents=tuple(robots_agent(a) for a in group.agents)
    if len({a.lower() for a in agents})!=len(agents):raise ValueError("Duplicate agents")
    allow=tuple(robots_path(p) for p in group.allow)
    deny=tuple(robots_path(p) for p in group.disallow)
    return RobotsGroup(agents,allow,deny)

def robots_groups(groups):
    rows=tuple(islice(groups,101))
    if not 1<=len(rows)<=100:raise ValueError("Invalid group inventory")
    return tuple(robots_group(g) for g in rows)

def robots_lines(group):
    group=robots_group(group)
    return tuple(["User-agent: "+a for a in group.agents]+["Allow: "+p for p in group.allow]+["Disallow: "+p for p in group.disallow])

def robots_document(groups,*,sitemaps=(),maximum=512000):
    if type(maximum) is not int or not 1<=maximum<=512000:raise ValueError("Invalid byte budget")
    rows=robots_groups(groups)
    urls=tuple(islice(sitemaps,101))
    if len(urls)>100:raise ValueError("Too many sitemap URLs")
    urls=tuple(robots_sitemap(u) for u in urls)
    blocks=["\n".join(robots_lines(g)) for g in rows]
    if urls:blocks.append("\n".join("Sitemap: "+u for u in dict.fromkeys(urls)))
    raw=("\n\n".join(blocks)+"\n").encode("ascii")
    if len(raw)>maximum:raise ValueError("Crawler document exceeds budget")
    return raw

def robots_deny_all():
    return robots_document([RobotsGroup(("*",),disallow=("/",))])

def robots_response(groups,*,sitemaps=(),maximum=512000):
    from starlette.responses import Response
    return Response(robots_document(groups,sitemaps=sitemaps,maximum=maximum),media_type="text/plain",headers={"Cache-Control":"public, max-age=300"})

def robots_router(groups,*,sitemaps=(),maximum=512000):
    from fastapi import APIRouter
    raw=robots_document(groups,sitemaps=sitemaps,maximum=maximum)
    from starlette.responses import Response
    router=APIRouter()
    @router.get("/robots.txt",include_in_schema=False)
    def render():return Response(raw,media_type="text/plain",headers={"Cache-Control":"public, max-age=300"})
    return router
