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
                    or item.page in checked or not isinstance(item.label,str) or not 1<=len(item.label)<=120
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

    def _link(self,request,item,*,active=None):
        params=dict(item.parameters)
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
        if not path.startswith("/") or path.startswith("//") or "\\" in path:
            raise ValueError("Invalid local navigation path")
        return {"name":item.page,"label":item.label,"url":path,"active":item.page==active}

    def menu(self,request,*,active=None):
        links=[]
        for item in self.items.values():
            # A child is not displayed when its parent is hidden.
            current=item
            allowed=True
            while current is not None:
                if self._link(request,current,active=active) is None:
                    allowed=False
                    break
                current=self.items.get(current.parent)
            if allowed:
                links.append(self._link(request,item,active=active))
        return tuple(row for row in links if row is not None)

    def breadcrumbs(self,request,page):
        if page not in self.items:
            return ()
        trail=[]
        current=self.items[page]
        while current is not None:
            link=self._link(request,current,active=page)
            if link is None:
                return ()
            trail.append(link)
            current=self.items.get(current.parent)
        return tuple(reversed(trail))


def navigation_router(root,items,*,authorize,context=None):
    """Mount normal authorized Folio pages with navigation template context."""
    nav=Navigation(root,items,authorize=authorize)
    if context is not None and not callable(context):
        raise TypeError("Expected context callback")
    def values(request,page,params):
        extra={} if context is None else dict(sync_call(context,request,page,params))
        if {"navigation","breadcrumbs"} & extra.keys():
            raise ValueError("Reserved navigation context")
        return {**extra,"navigation":nav.menu(request,active=page.name),
                "breadcrumbs":nav.breadcrumbs(request,page.name)}
    return page_router(root,authorize=lambda *a:sync_call(authorize,*a) is True,context=values)
