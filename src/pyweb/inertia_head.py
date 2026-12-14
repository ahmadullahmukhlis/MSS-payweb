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
        metadata=self.head(request,component)
        if not isinstance(metadata,PageHead):raise TypeError("Expected PageHead")
        marker=b"</head>"
        body=response.body
        if marker not in body:raise RuntimeError("Inertia template missing head")
        body=body.replace(marker,str(metadata.render()).encode("utf-8")+marker,1)
        response.body=body
        response.headers["content-length"]=str(len(body))
        return response
