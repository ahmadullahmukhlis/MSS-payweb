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
    def render(self,name,**values):
        if not isinstance(name,str) or not name.endswith(".html") or name.startswith("/") or any(p in ("",".","..") for p in name.split("/")) or "\\" in name:raise ValueError("Invalid view name")
        result=self.env.get_template(name).render(**values)
        if len(result.encode())>1048576:raise ValueError("View output too large")
        return HTMLResponse(result,headers={"Cache-Control":"no-store"})
