"""Server-driven component actions, using validated inputs and existing auth dependencies."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from jinja2 import Environment, select_autoescape

class ActionInput(BaseModel):
    action: str
    data: dict

class Components:
    def __init__(self,authorize): self.components={}; self.authorize=authorize; self.env=Environment(autoescape=select_autoescape(default=True))
    def register(self,name,template,load,actions):
        if not name.isidentifier() or name in self.components: raise ValueError('Invalid component')
        self.components[name]=(self.env.from_string(template),load,dict(actions))
    def router(self,current_user):
        router=APIRouter(prefix='/components',tags=['components'])
        def component(name,user):
            if name not in self.components: raise HTTPException(404,'Unknown component')
            if not self.authorize(user,name): raise HTTPException(403,'Forbidden')
            return self.components[name]
        @router.get('/{name}')
        def show(name:str,user=Depends(current_user)):
            template,load,_=component(name,user); return {'html':template.render(**load(user))}
        @router.post('/{name}')
        def act(name:str,request:ActionInput,user=Depends(current_user)):
            template,load,actions=component(name,user)
            if request.action not in actions: raise HTTPException(400,'Unknown action')
            schema,handler=actions[request.action]
            try: data=schema.model_validate(request.data)
            except ValueError: raise HTTPException(422,'Invalid component data')
            handler(user,data); return {'html':template.render(**load(user))}
        return router
