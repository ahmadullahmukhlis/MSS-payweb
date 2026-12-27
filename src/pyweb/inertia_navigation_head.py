"""Expose safe page metadata as an always-resolved Inertia prop."""
from .inertia_head import HeadInertia,PageHead
from .inertia import always
class NavigationHead(HeadInertia):
    def render(self,request,component,props=None,**kwargs):
        from .inertia import Inertia
        from .orm_tools import sync_call
        if props is not None and not isinstance(props,dict):
            raise TypeError("Props must be dictionaries")
        values=dict(props or {})
        if "pageHead" in values:
            raise ValueError("Reserved pageHead property")
        metadata=None
        def resolve():
            nonlocal metadata
            if metadata is None:
                candidate=sync_call(self.head,request,component)
                metadata=validate_head(candidate)
            return head_payload(metadata)
        # Always props are evaluated only after the base protocol admits
        # the request. Preserve the configured template and renderer.
        values["pageHead"]=always(resolve)
        response=Inertia.render(self,request,component,values,**kwargs)
        if response.media_type=="text/html" and metadata is not None:
            marker=b"</head>"
            if marker not in response.body:
                raise RuntimeError("Inertia template missing head")
            response.body=response.body.replace(marker,metadata.render_bytes()+marker,1)
            response.headers["content-length"]=str(len(response.body))
        return response


def validate_component(name):
    import re
    if not isinstance(name,str) or len(name)>200 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",name):raise ValueError("Invalid component")
    return name

def validate_head(head):
    if not isinstance(head,PageHead):raise TypeError("Expected PageHead")
    head.render()
    return head

def validate_registry(registry):
    if not isinstance(registry,dict) or not 1<=len(registry)<=1000:raise ValueError("Invalid head registry")
    result={}
    for name,head in registry.items():
        validate_component(name)
        if not callable(head):validate_head(head)
        result[name]=head
    return result

def resolve_head(registry,request,component,*,default=None):
    component=validate_component(component)
    head=validate_registry(registry).get(component,default)
    if head is None:raise LookupError("Unregistered page head")
    from .orm_tools import sync_call
    return validate_head(sync_call(head,request) if callable(head) else head)

def head_callback(registry,*,default=None):
    rows=validate_registry(registry)
    if default is not None and not callable(default):validate_head(default)
    return lambda request,component:resolve_head(rows,request,component,default=default)

def head_payload(head):
    head=validate_head(head)
    return {"title":head.title,"description":head.description}

def preload_inventory(heads):
    if not isinstance(heads,(tuple,list)) or len(heads)>1000:raise ValueError("Invalid head selection")
    return tuple(dict.fromkeys(a for head in heads for a in validate_head(head).module_preloads))

def head_changes(previous,current):
    a,b=map(validate_head,(previous,current))
    return {"title_changed":a.title!=b.title,"description_changed":a.description!=b.description,"added_preloads":tuple(sorted(set(b.module_preloads)-set(a.module_preloads))),"removed_preloads":tuple(sorted(set(a.module_preloads)-set(b.module_preloads)))}

def registry_coverage(registry,components):
    rows=validate_registry(registry)
    if not isinstance(components,(tuple,list)) or len(components)>1000:raise ValueError("Invalid component list")
    names=set(map(validate_component,components))
    return {"missing":tuple(sorted(names-rows.keys())),"unused":tuple(sorted(rows.keys()-names))}

def registered_navigation(registry,*,default=None,**kwargs):
    return NavigationHead(head=head_callback(registry,default=default),**kwargs)


def layered_head_callback(default,registry,*,fallback=None):
    """Combine request defaults and per-component metadata without shared mutation."""
    from .orm_tools import sync_call
    if not callable(default):
        validate_head(default)
    rows=validate_registry(registry)
    if fallback is not None and not callable(fallback):
        validate_head(fallback)
    def callback(request,component):
        validate_component(component)
        base=validate_head(sync_call(default,request) if callable(default) else default)
        selected=rows.get(component,fallback)
        if selected is None:
            return base
        override=validate_head(sync_call(selected,request) if callable(selected) else selected)
        return base.merge(override)
    return callback
