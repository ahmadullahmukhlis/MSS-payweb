"""Request-local document metadata for Jinja views."""
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from html import escape
import json
from markupsafe import Markup

def _url(value):
    if not isinstance(value, str) or any(ord(c) < 33 or ord(c) == 127 for c in value) or "\\" in value:
        raise ValueError("Invalid metadata URL")
    p = urlsplit(value)
    if p.scheme not in ("http", "https") or not p.hostname or p.username is not None or p.password is not None:
        raise ValueError("Expected an absolute HTTP(S) URL")
    return value

def _text(value):
    if not isinstance(value, str) or len(value) > 8192:
        raise ValueError("Invalid metadata text")
    return escape(value, quote=True)

@dataclass
class Head:
    title: str = ""
    description: str = ""
    canonical: str | None = None
    robots: str | None = None
    open_graph: dict = field(default_factory=dict)
    alternate: dict = field(default_factory=dict)
    structured_data: list = field(default_factory=list)
    preload: list = field(default_factory=list)
    preconnect: list = field(default_factory=list)

    twitter: dict = field(default_factory=dict)

    def with_title(self,value):
        _text(value)
        self.title=value
        return self

    def with_description(self,value):
        _text(value)
        self.description=value
        return self

    def with_canonical(self,url):
        self.canonical=_url(url)
        return self

    def no_index(self):
        self.robots='noindex, nofollow'
        return self

    def with_open_graph(self,key,value):
        import re
        if not isinstance(key,str) or not re.fullmatch(r'[a-z][a-z0-9_:.-]{0,63}',key): raise ValueError('Invalid Open Graph key')
        _text(value)
        if key in ('url','image','image:url','video','audio'): _url(value)
        self.open_graph[key]=value
        return self

    def with_twitter(self,key,value):
        from dataclasses import replace
        candidate=replace(self,twitter={**self.twitter,key:value})
        candidate.render()
        self.twitter=candidate.twitter
        return self

    def with_alternate(self,language,url):
        import re
        if not isinstance(language,str) or not re.fullmatch(r'[A-Za-z0-9-]{1,35}',language): raise ValueError('Invalid language')
        self.alternate[language]=_url(url)
        return self

    def with_structured_data(self,value):
        from dataclasses import replace
        from copy import deepcopy
        candidate=replace(self,structured_data=[*self.structured_data,deepcopy(value)])
        candidate.render()
        self.structured_data=candidate.structured_data
        return self

    def with_preload(self,url,kind):
        from dataclasses import replace
        candidate=replace(self,preload=[*self.preload,(url,kind)])
        candidate.render()
        self.preload=candidate.preload
        return self

    def with_preconnect(self,url):
        from dataclasses import replace
        candidate=replace(self,preconnect=[*self.preconnect,url])
        candidate.render()
        self.preconnect=candidate.preconnect
        return self

    def render(self):
        tags = []
        if self.title:
            tags.append(f"<title>{_text(self.title)}</title>")
        if self.description:
            tags.append(f'<meta name="description" content="{_text(self.description)}">')
        if self.canonical:
            tags.append(f'<link rel="canonical" href="{_text(_url(self.canonical))}">')
        if self.robots:
            tags.append(f'<meta name="robots" content="{_text(self.robots)}">')
        for key, value in sorted(self.open_graph.items()):
            import re
            if not re.fullmatch(r"[a-z][a-z0-9_:.-]{0,63}", key):
                raise ValueError("Invalid Open Graph key")
            if key in ("url", "image", "image:url", "video", "audio"):
                _url(value)
            tags.append(f'<meta property="og:{key}" content="{_text(value)}">')
        if not isinstance(self.twitter, dict) or len(self.twitter) > 16:
            raise ValueError("Invalid Twitter metadata")
        for key, value in sorted(self.twitter.items()):
            if key not in ("card", "site", "creator", "title", "description", "image", "image:alt"):
                raise ValueError("Invalid Twitter metadata key")
            if key == "image":
                _url(value)
            if key == "card" and value not in ("summary", "summary_large_image", "app", "player"):
                raise ValueError("Invalid Twitter card")
            tags.append(f'<meta name="twitter:{key}" content="{_text(value)}">')
        for lang, value in sorted(self.alternate.items()):
            import re
            if not re.fullmatch(r"[A-Za-z0-9-]{1,35}", lang):
                raise ValueError("Invalid alternate language")
            tags.append(f'<link rel="alternate" hreflang="{lang}" href="{_text(_url(value))}">')
        if not isinstance(self.preload,list) or len(self.preload)>32 or not isinstance(self.preconnect,list) or len(self.preconnect)>16:
            raise ValueError("Invalid resource hint budget")
        seen=set()
        for item in self.preload:
            if not isinstance(item,tuple) or len(item)!=2:raise ValueError("Expected preload URL and resource type")
            url,kind=item
            if kind not in ("script","style","font","image","fetch"):raise ValueError("Invalid preload type")
            url=_url(url)
            if (url,kind) in seen:raise ValueError("Duplicate preload")
            seen.add((url,kind))
            cross=' crossorigin="anonymous"' if kind in ("font","fetch") else ''
            tags.append(f'<link rel="preload" href="{_text(url)}" as="{kind}"{cross}>')
        seen=set()
        for url in self.preconnect:
            url=_url(url)
            parsed=urlsplit(url)
            if parsed.path not in ("","/") or parsed.query or parsed.fragment or url in seen:raise ValueError("Expected unique preconnect origin")
            seen.add(url)
            tags.append(f'<link rel="preconnect" href="{_text(url)}" crossorigin="anonymous">')
        for value in self.structured_data:
            if not isinstance(value, dict):
                raise TypeError("JSON-LD requires an object")
            encoded = json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            if len(encoded) > 65536:
                raise ValueError("JSON-LD too large")
            encoded = encoded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            tags.append('<script type="application/ld+json">' + encoded + '</script>')
        return Markup("\n".join(tags))


    def clone(self):
        from copy import deepcopy
        result=deepcopy(self)
        result.render()
        return result

    def with_robots(self,*directives):
        allowed={"index","noindex","follow","nofollow","noarchive","nosnippet","noimageindex"}
        if not directives or any(d not in allowed for d in directives) or len(set(directives))!=len(directives) or {"index","noindex"}<=set(directives) or {"follow","nofollow"}<=set(directives):
            raise ValueError("Invalid robots policy")
        self.robots=", ".join(directives)
        return self

    def without_canonical(self):
        self.canonical=None
        return self

    def without_open_graph(self,*keys):
        for key in keys:
            self.open_graph.pop(key,None)
        return self

    def without_twitter(self,*keys):
        for key in keys:
            self.twitter.pop(key,None)
        return self

    def without_alternates(self,*languages):
        for language in languages:
            self.alternate.pop(language,None)
        return self

    def with_open_graph_many(self,values):
        if not isinstance(values,dict) or len(values)>64:
            raise ValueError("Invalid metadata mapping")
        candidate=self.clone()
        for key,value in values.items():
            candidate.with_open_graph(key,value)
        candidate.render()
        self.open_graph=candidate.open_graph
        return self

    def with_alternates(self,values):
        if not isinstance(values,dict) or len(values)>100:
            raise ValueError("Invalid alternate mapping")
        candidate=self.clone()
        for language,url in values.items():
            candidate.with_alternate(language,url)
        candidate.render()
        self.alternate=candidate.alternate
        return self

    def clear_resource_hints(self):
        self.preload=[]
        self.preconnect=[]
        return self

    def render_bounded(self,*,maximum_bytes=262144):
        if type(maximum_bytes) is not int or not 1<=maximum_bytes<=1048576:
            raise ValueError("Invalid metadata budget")
        rendered=self.render()
        if len(rendered.encode("utf-8"))>maximum_bytes:
            raise ValueError("Document metadata exceeds budget")
        return rendered
