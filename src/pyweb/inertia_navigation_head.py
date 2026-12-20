"""Expose safe page metadata as an always-resolved Inertia prop."""
from .inertia_head import HeadInertia,PageHead
from .inertia import always
class NavigationHead(HeadInertia):
    def render(self,request,component,props=None,**kwargs):
        metadata=self.head(request,component)
        if not isinstance(metadata,PageHead):raise TypeError("Expected PageHead")
        metadata.render()
        values=dict(props or {})
        if "pageHead" in values:raise ValueError("Reserved pageHead property")
        values["pageHead"]=always({"title":metadata.title,"description":metadata.description})
        # The parent full-page renderer invokes the callback again; use an
        # immutable request-local adapter instead of mutating shared state.
        adapter=HeadInertia(self.asset_url,self.version,shared=self.shared,
            encrypt_history=self.encrypt_history,ssr=self.ssr,head=lambda req,name:metadata)
        return adapter.render(request,component,values,**kwargs)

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
    return validate_head(head(request) if callable(head) else head)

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
