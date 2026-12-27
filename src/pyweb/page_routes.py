"""Explicitly mounted, Folio-inspired file-based HTML routes."""
from dataclasses import dataclass
from pathlib import Path
import re

from fastapi import APIRouter, HTTPException, Request
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.responses import HTMLResponse
from .orm_tools import sync_call

STATIC=re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}\Z')
PARAM=re.compile(r'\[([a-zA-Z_][a-zA-Z0-9_]{0,63})\]\Z')


@dataclass(frozen=True)
class Page:
    template:str
    path:str
    name:str
    segments:tuple


def discover_pages(root,*,maximum_pages=1000,maximum_files=10000):
    if type(maximum_pages) is not int or not 1<=maximum_pages<=1000 or type(maximum_files) is not int or not 1<=maximum_files<=100000:
        raise ValueError('Invalid discovery budget')
    root=Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError('Expected a trusted pages directory')
    pages=[]
    shapes=set()
    from itertools import islice
    files=list(islice(root.rglob('*.html'),maximum_files+1))
    if len(files)>maximum_files:raise ValueError('Page file budget exceeded')
    for file in sorted(files):
        relative=file.relative_to(root)
        if any(part.startswith(('_','.')) for part in relative.parts):
            continue
        if not file.is_file() or any(p.is_symlink() for p in (file,*file.parents) if p!=root and root in p.parents):
            raise ValueError('Page symlinks are not supported')
        segments=list(relative.with_suffix('').parts)
        if segments[-1]=='index':segments.pop()
        if len(segments)>12:raise ValueError('Page nesting limit exceeded')
        params=set();path=[];shape=[];priority=[]
        for segment in segments:
            match=PARAM.fullmatch(segment)
            if match:
                name=match.group(1)
                if name in params:raise ValueError('Duplicate page parameter')
                params.add(name)
                path.append('{'+name+'}');shape.append('{}');priority.append(1)
            elif STATIC.fullmatch(segment):
                path.append(segment);shape.append(segment);priority.append(0)
            else:raise ValueError('Invalid page filename: '+relative.as_posix())
        signature=tuple(shape)
        if signature in shapes:raise ValueError('Conflicting page route: '+relative.as_posix())
        shapes.add(signature)
        route='/'+ '/'.join(path)
        name='pages.'+('.'.join(segments) if segments else 'index')
        pages.append(Page(relative.as_posix(),route,name,tuple(priority)))
        if len(pages)>maximum_pages:raise ValueError('Page route limit exceeded')
    # Static segments win over parameters at the earliest differing position.
    return sorted(pages,key=lambda page:(page.segments,page.path))


def page_router(root,*,authorize,context=None,maximum_pages=1000,maximum_files=10000):
    """Mount trusted templates at startup; require an explicit access policy."""
    if not callable(authorize) or (context is not None and not callable(context)):
        raise TypeError('Expected page authorization and optional context callbacks')
    pages=discover_pages(root,maximum_pages=maximum_pages,maximum_files=maximum_files)
    env=Environment(loader=FileSystemLoader(str(Path(root).resolve())),autoescape=select_autoescape(['html','xml'],default=True))
    router=APIRouter()
    def endpoint(page,template):
        def render(request:Request):
            params=dict(request.path_params)
            if sync_call(authorize,request,page,params.copy()) is not True:
                raise HTTPException(404,'Page not found',headers={'Cache-Control':'no-store'})
            values={} if context is None else dict(sync_call(context,request,page,params.copy()))
            if 'params' in values:raise ValueError('params is a reserved page context key')
            return HTMLResponse(template.render(params=params,**values),headers={'Cache-Control':'no-store'})
        return render
    for page in pages:
        template=env.get_template(page.template)
        router.add_api_route(page.path,endpoint(page,template),methods=['GET'],name=page.name,response_class=HTMLResponse,include_in_schema=False)
    return router


def page_parameters(page):
    if not isinstance(page,Page):
        raise TypeError("Expected Page")
    return tuple(re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)\}",page.path))

def page_catalog(root):
    return {page.name:{"path":page.path,"template":page.template,"parameters":page_parameters(page)} for page in discover_pages(root)}

def page_by_name(root,name):
    if not isinstance(name,str) or not name:
        raise ValueError("Invalid page name")
    return next((page for page in discover_pages(root) if page.name==name),None)

def require_page(root,name):
    page=page_by_name(root,name)
    if page is None:
        raise KeyError(name)
    return page

def static_pages(root):
    return tuple(page for page in discover_pages(root) if not page_parameters(page))

def dynamic_pages(root):
    return tuple(page for page in discover_pages(root) if page_parameters(page))

def pages_under(root,prefix):
    if not isinstance(prefix,str) or not prefix.startswith("/") or "//" in prefix or any(p in (".","..") for p in prefix.split("/")):
        raise ValueError("Invalid page prefix")
    prefix=prefix.rstrip("/")
    return tuple(page for page in discover_pages(root) if page.path==prefix or page.path.startswith(prefix+"/"))

def page_path(page,**parameters):
    from urllib.parse import quote
    expected=page_parameters(page)
    if set(parameters)!=set(expected):
        raise ValueError("Invalid page parameters")
    for value in parameters.values():
        if not isinstance(value,str) or not 1<=len(value)<=1024 or value in (".","..") or any(c in "/\\%?#" or ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid page parameter")
    return re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)\}",lambda m:quote(parameters[m[1]],safe=""),page.path)

def named_page_path(root,name,**parameters):
    return page_path(require_page(root,name),**parameters)

def page_inventory(root):
    pages=discover_pages(root)
    dynamic=sum(bool(page_parameters(p)) for p in pages)
    return {"total":len(pages),"static":len(pages)-dynamic,"dynamic":dynamic,"names":tuple(p.name for p in pages)}
