"""Connect the existing component registry to trusted filesystem views."""
from pathlib import Path
from jinja2 import Environment,FileSystemLoader,StrictUndefined,select_autoescape
from fastapi.responses import HTMLResponse
from .blade_components import Components
class ComponentViews:
    def __init__(self,root,components):
        root=Path(root).resolve(strict=True)
        if not root.is_dir() or not isinstance(components,Components):raise ValueError("Expected views and components")
        self.env=Environment(loader=FileSystemLoader(str(root)),autoescape=select_autoescape(default=True),undefined=StrictUndefined)
        self.env.globals["component"]=components.render
    def render(self,template_name,**values):
        name=template_name
        if not isinstance(name,str) or not name.endswith(".html") or name.startswith("/") or any(p in ("",".","..") for p in name.split("/")) or "\\" in name:raise ValueError("Invalid view name")
        result=self.env.get_template(name).render(**values)
        if len(result.encode())>1048576:raise ValueError("View output too large")
        return HTMLResponse(result,headers={"Cache-Control":"no-store"})

    def validate_name(self,name):
        if not isinstance(name,str) or not name.endswith('.html') or name.startswith('/') or any(p in ('','.','..') for p in name.split('/')) or '\\' in name or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('Invalid view name')
        return name

    def exists(self,name):
        from jinja2 import TemplateNotFound
        try:self.env.get_template(self.validate_name(name))
        except TemplateNotFound:return False
        return True

    def names(self):
        return tuple(sorted(n for n in self.env.list_templates(extensions=['html']) if self.validate_name(n)))

    def source(self,name):
        source,_,_=self.env.loader.get_source(self.env,self.validate_name(name))
        if len(source.encode())>1048576:raise ValueError('View source too large')
        return source

    def variables(self,name):
        from jinja2 import meta
        return tuple(sorted(meta.find_undeclared_variables(self.env.parse(self.source(name)))))

    def missing_variables(self,name,values):
        if not isinstance(values,dict):raise TypeError('Expected view data')
        return tuple(k for k in self.variables(name) if k not in values)

    def render_checked(self,template_name,**values):
        missing=self.missing_variables(template_name,values)
        if missing:raise ValueError('Missing view variables: '+', '.join(missing))
        return self.render(template_name,**values)

    def render_bounded(self,template_name,*,max_bytes=1048576,**values):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError('Invalid view budget')
        response=self.render(template_name,**values)
        if len(response.body)>max_bytes:raise ValueError('View output too large')
        return response

    def render_status(self,template_name,*,status=200,**values):
        if type(status) is not int or not 200<=status<=599 or status in (204,205,304):raise ValueError('Invalid HTML status')
        response=self.render(template_name,**values)
        response.status_code=status
        return response

    def catalog(self):
        return {n:{'variables':self.variables(n),'source_bytes':len(self.source(n).encode())} for n in self.names()}
