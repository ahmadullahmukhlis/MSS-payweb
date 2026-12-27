"""Trusted server-defined HTML head additions for Inertia full-page responses."""
from html import escape
from dataclasses import dataclass
from markupsafe import Markup
from .inertia import Inertia,local_url

@dataclass(frozen=True)
class PageHead:
    title:str=""
    description:str=""
    module_preloads:tuple=()
    def render(self):
        if not isinstance(self.title,str) or not isinstance(self.description,str) or len(self.title)>512 or len(self.description)>2048:
            raise ValueError("Invalid page metadata")
        if not isinstance(self.module_preloads,tuple) or len(self.module_preloads)>32:
            raise ValueError("Invalid preload list")
        tags=[]
        if self.title:tags.append("<title>"+escape(self.title)+"</title>")
        if self.description:tags.append('<meta name="description" content="'+escape(self.description,quote=True)+'">')
        for asset in dict.fromkeys(self.module_preloads):
            path=local_url(asset)
            if "#" in path: raise ValueError("Invalid preload path")
            tags.append('<link rel="modulepreload" href="'+escape(path,quote=True)+'">')
        return Markup("".join(tags))

    def with_title(self,title):
        from dataclasses import replace
        result=replace(self,title=title)
        result.render()
        return result

    def with_description(self,description):
        from dataclasses import replace
        result=replace(self,description=description)
        result.render()
        return result

    def with_preloads(self,paths):
        from dataclasses import replace
        result=replace(self,module_preloads=tuple(paths))
        result.render()
        return result

    def append_preloads(self,*paths):
        return self.with_preloads(dict.fromkeys((*self.module_preloads,*paths)))

    def without_preloads(self):
        return self.with_preloads(())

    def as_dict(self):
        return {'title':self.title,'description':self.description,'module_preloads':list(self.module_preloads)}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)-{'title','description','module_preloads'}: raise ValueError('invalid head')
        paths=data.get('module_preloads',())
        if not isinstance(paths,(list,tuple)): raise ValueError('invalid preloads')
        result=cls(title=data.get('title',''),description=data.get('description',''),module_preloads=tuple(paths))
        result.render()
        return result

    def merge(self,other):
        return self.with_title(other.title or self.title).with_description(other.description or self.description).append_preloads(*other.module_preloads)

    def is_empty(self):
        return not (self.title or self.description or self.module_preloads)

    def render_bytes(self):
        return str(self.render()).encode('utf-8')

    def preload_count(self):
        return len(set(self.module_preloads))

    def has_preload(self,path):
        return local_url(path) in self.module_preloads

    def remove_preloads(self,*paths):
        checked=tuple(local_url(p) for p in paths)
        return self.with_preloads(p for p in self.module_preloads if p not in checked)

    def select_preloads(self,paths):
        if not isinstance(paths,(tuple,list)) or len(paths)>32:raise ValueError('Invalid selection')
        return self.with_preloads(p for p in self.module_preloads if p in paths)

    def without_title(self):
        return self.with_title('')

    def without_description(self):
        return self.with_description('')

    def render_size(self):
        return len(self.render_bytes())

    def require_budget(self,maximum):
        if type(maximum) is not int or not 1<=maximum<=1048576 or self.render_size()>maximum:raise ValueError('Head exceeds budget')
        return self

    def digest(self):
        import hashlib
        return hashlib.sha256(self.render_bytes()).hexdigest()

    def difference(self,other):
        if not isinstance(other,PageHead):raise TypeError('Expected PageHead')
        return {'title_changed':self.title!=other.title,'description_changed':self.description!=other.description,'preloads_added':tuple(p for p in other.module_preloads if p not in self.module_preloads),'preloads_removed':tuple(p for p in self.module_preloads if p not in other.module_preloads)}

class HeadInertia(Inertia):
    def __init__(self,*args,head,**kwargs):
        super().__init__(*args,**kwargs)
        if not callable(head):raise TypeError("Request-scoped head callback required")
        self.head=head
        original=self.template
        # Reuse the parent protocol and SSR behavior; request-specific wrapper is isolated.
        self.template=original

    def render(self,request,component,props=None,**kwargs):
        response=super().render(request,component,props,**kwargs)
        if response.media_type!="text/html" or response.status_code>=400: return response
        if request.headers.get("X-Inertia")=="true": return response
        from .orm_tools import sync_call
        metadata=sync_call(self.head,request,component)
        if not isinstance(metadata,PageHead):raise TypeError("Expected PageHead")
        marker=b"</head>"
        body=response.body
        if marker not in body:raise RuntimeError("Inertia template missing head")
        body=body.replace(marker,str(metadata.render()).encode("utf-8")+marker,1)
        response.body=body
        response.headers["content-length"]=str(len(body))
        return response
