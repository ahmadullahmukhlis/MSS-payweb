"""Generate local named page links and policy-filtered navigation for Folio."""
from dataclasses import dataclass,field
from types import MappingProxyType
from urllib.parse import urlencode
import re

from .page_routes import discover_pages,page_path,page_router
from .orm_tools import sync_call


@dataclass(frozen=True)
class NavItem:
    page: str
    label: str
    parameters: dict=field(default_factory=dict)
    parent: str|None=None


class Navigation:
    def __init__(self,root,items,*,authorize):
        if not callable(authorize) or not isinstance(items,(tuple,list)) or len(items)>1000:
            raise ValueError("Explicit navigation policy required")
        pages={p.name:p for p in discover_pages(root)}
        checked={}
        for item in items:
            if (not isinstance(item,NavItem) or not isinstance(item.page,str) or item.page not in pages
                    or item.page in checked or not isinstance(item.label,str) or not 1<=len(item.label)<=120 or not item.label.strip()
                    or any(ord(c)<32 or ord(c)==127 for c in item.label)
                    or not isinstance(item.parameters,dict)
                    or item.parent is not None and not isinstance(item.parent,str)):
                raise ValueError("Invalid navigation item")
            page_path(pages[item.page],**item.parameters)
            checked[item.page]=NavItem(item.page,item.label,MappingProxyType(dict(item.parameters)),item.parent)
        for item in checked.values():
            seen={item.page}
            parent=item.parent
            while parent is not None:
                if parent in seen or parent not in checked or len(seen)>=32:
                    raise ValueError("Invalid navigation hierarchy")
                seen.add(parent)
                parent=checked[parent].parent
        self.pages=MappingProxyType(pages)
        self.items=MappingProxyType(checked)
        self.authorize=authorize

    def _link(self,request,item,*,active=None,active_parameters=None):
        params=dict(item.parameters)
        if item.page==active and active_parameters is not None:
            if not isinstance(active_parameters,dict):raise ValueError('Invalid active page parameters')
            params=dict(active_parameters)
        page=self.pages[item.page]
        if sync_call(self.authorize,request,page,params.copy()) is not True:
            return None
        # Starlette reverse routing supplies mount/include_router prefixes.
        # Validate parameters with page_path, then replace the unencoded
        # path suffix with its encoded counterpart.
        suffix=page_path(page,**params)
        raw_suffix=re.sub(r"\{([^}]+)\}",lambda m:params[m[1]],page.path)
        path=str(request.url_for(page.name,**params).path)
        if not path.endswith(raw_suffix):
            # URL.path may already be quoted by a framework implementation.
            if not path.endswith(suffix):
                raise ValueError("Page route mismatch")
            raw_suffix=suffix
        path=path[:-len(raw_suffix)]+suffix
        if any(ord(c)<32 or ord(c)==127 for c in path) or not path.startswith("/") or path.startswith("//") or "\\" in path:
            raise ValueError("Invalid local navigation path")
        return {"name":item.page,"label":item.label,"url":path,"active":item.page==active}

    def _resolved(self,request,active,active_parameters=None):
        # Cache only for this rendering operation, never across requests.
        links={}
        visible={}
        def resolve(name):
            if name in visible:return visible[name]
            item=self.items[name]
            if item.parent is not None and not resolve(item.parent):
                visible[name]=False
                return False
            link=self._link(request,item,active=active,active_parameters=active_parameters)
            visible[name]=link is not None
            if link is not None:links[name]=link
            return visible[name]
        for name in self.items:resolve(name)
        return links

    def _breadcrumbs(self,links,page):
        if page not in links:return ()
        trail=[]
        current=self.items[page]
        while current is not None:
            trail.append(dict(links[current.page]))
            current=self.items.get(current.parent)
        return tuple(reversed(trail))

    def context(self,request,*,active=None,active_parameters=None):
        links=self._resolved(request,active,active_parameters)
        return {"navigation":tuple(dict(links[name]) for name in self.items if name in links),
                "breadcrumbs":self._breadcrumbs(links,active)}

    def tree(self,request,*,active=None,active_parameters=None):
        links=self._resolved(request,active,active_parameters)
        children={None:[]}
        for name in self.items:
            if name not in links:continue
            children.setdefault(self.items[name].parent,[]).append(name)
        def node(name):
            return {**links[name],"children":tuple(node(child) for child in children.get(name,()))}
        return tuple(node(name) for name in children[None])

    def menu(self,request,*,active=None,active_parameters=None):
        return self.context(request,active=active,active_parameters=active_parameters)["navigation"]

    def breadcrumbs(self,request,page,*,active_parameters=None):
        # A standalone breadcrumb lookup should not inspect unrelated pages.
        if page not in self.items:return ()
        chain=[]
        current=self.items[page]
        while current is not None:
            chain.append(current)
            current=self.items.get(current.parent)
        links={}
        for item in reversed(chain):
            link=self._link(request,item,active=page,active_parameters=active_parameters)
            if link is None:return ()
            links[item.page]=link
        return self._breadcrumbs(links,page)


def navigation_router(root,items,*,authorize,context=None):
    """Mount normal authorized Folio pages with navigation template context."""
    nav=Navigation(root,items,authorize=authorize)
    if context is not None and not callable(context):
        raise TypeError("Expected context callback")
    def values(request,page,params):
        extra={} if context is None else dict(sync_call(context,request,page,params))
        if {"navigation","breadcrumbs"} & extra.keys():
            raise ValueError("Reserved navigation context")
        return {**extra,**nav.context(request,active=page.name,active_parameters=params)}
    return page_router(root,authorize=lambda *a:sync_call(authorize,*a) is True,context=values)
