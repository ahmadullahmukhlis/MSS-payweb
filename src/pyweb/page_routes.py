"""Explicitly mounted, Folio-inspired file-based HTML routes."""
from dataclasses import dataclass
from pathlib import Path
import re

from fastapi import APIRouter, HTTPException, Request
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.responses import HTMLResponse

STATIC=re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}\Z')
PARAM=re.compile(r'\[([a-zA-Z_][a-zA-Z0-9_]{0,63})\]\Z')


@dataclass(frozen=True)
class Page:
    template:str
    path:str
    name:str
    segments:tuple


def discover_pages(root):
    root=Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError('Expected a trusted pages directory')
    pages=[]
    shapes=set()
    for file in sorted(root.rglob('*.html')):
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
        if len(pages)>1000:raise ValueError('Page route limit exceeded')
    # Static segments win over parameters at the earliest differing position.
    return sorted(pages,key=lambda page:(page.segments,page.path))


def page_router(root,*,authorize,context=None):
    """Mount trusted templates at startup; require an explicit access policy."""
    if not callable(authorize) or (context is not None and not callable(context)):
        raise TypeError('Expected page authorization and optional context callbacks')
    pages=discover_pages(root)
    env=Environment(loader=FileSystemLoader(str(Path(root).resolve())),autoescape=select_autoescape(['html','xml'],default=True))
    router=APIRouter()
    def endpoint(page,template):
        def render(request:Request):
            params=dict(request.path_params)
            if not authorize(request,page,params.copy()):
                raise HTTPException(404,'Page not found',headers={'Cache-Control':'no-store'})
            values={} if context is None else dict(context(request,page,params.copy()))
            if 'params' in values:raise ValueError('params is a reserved page context key')
            return HTMLResponse(template.render(params=params,**values),headers={'Cache-Control':'no-store'})
        return render
    for page in pages:
        template=env.get_template(page.template)
        router.add_api_route(page.path,endpoint(page,template),methods=['GET'],name=page.name,response_class=HTMLResponse,include_in_schema=False)
    return router
