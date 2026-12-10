from .reactive import Components
from fastapi import HTTPException
class BoundedComponents(Components):
    def __init__(self,*args,max_html_bytes=262144,**kwargs):
        if type(max_html_bytes) is not int or not 1<=max_html_bytes<=4194304:raise ValueError("Invalid HTML budget")
        super().__init__(*args,**kwargs)
        self.max_html_bytes=max_html_bytes
    def register(self,name,template,load,actions):
        super().register(name,template,load,actions)
        compiled,loader,handlers=self.components[name]
        limit=self.max_html_bytes
        class BoundedTemplate:
            def render(self,**data):
                html=compiled.render(**data)
                if len(html.encode("utf-8"))>limit:raise HTTPException(500,"Component output exceeds budget",headers={"Cache-Control":"no-store"})
                return html
        self.components[name]=(BoundedTemplate(),loader,handlers)
