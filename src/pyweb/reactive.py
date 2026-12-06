"""Server-rendered components with explicit action policies and validated input."""
import json
import re
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from jinja2 import Environment, select_autoescape

SAFE={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
NAME=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,127}\Z')


class ActionInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action: str=Field(min_length=1,max_length=128)
    data: dict


class Components:
    def __init__(self,authorize,*,authorize_action=None,max_data_bytes=65536):
        if not callable(authorize) or (authorize_action is not None and not callable(authorize_action)):
            raise TypeError('Expected authorization callbacks')
        if type(max_data_bytes) is not int or not 1<=max_data_bytes<=1048576:
            raise ValueError('Invalid component data limit')
        self.components={}
        self.authorize=authorize
        self.authorize_action=authorize_action
        self.max_data_bytes=max_data_bytes
        self.env=Environment(autoescape=select_autoescape(default=True))

    def register(self,name,template,load,actions):
        if not isinstance(name,str) or not NAME.fullmatch(name) or name in self.components:
            raise ValueError('Invalid component')
        if not callable(load):
            raise TypeError('Expected component loader')
        validated={}
        for action,(schema,handler) in actions.items():
            if not isinstance(action,str) or not NAME.fullmatch(action):
                raise ValueError('Invalid action name')
            if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(handler):
                raise TypeError('Expected Pydantic schema and action handler')
            validated[action]=(schema,handler)
        self.components[name]=(self.env.from_string(template),load,validated)

    def router(self,current_user):
        router=APIRouter(prefix='/components',tags=['components'])

        def fail(status,detail):
            return HTTPException(status,detail,headers=SAFE)

        def component(name,user):
            if name not in self.components: raise fail(404,'Unknown component')
            if not self.authorize(user,name): raise fail(403,'Forbidden')
            return self.components[name]

        def render(template,load,user,response):
            response.headers.update(SAFE)
            return {'html':template.render(**load(user))}

        @router.get('/{name}')
        def show(name:str,response:Response,user=Depends(current_user)):
            template,load,_=component(name,user)
            return render(template,load,user,response)

        @router.post('/{name}')
        def act(name:str,request:ActionInput,response:Response,user=Depends(current_user)):
            template,load,actions=component(name,user)
            if request.action not in actions: raise fail(400,'Unknown action')
            if self.authorize_action is not None and not self.authorize_action(user,name,request.action):
                raise fail(403,'Forbidden action')
            try:
                if len(json.dumps(request.data,ensure_ascii=False,allow_nan=False).encode('utf-8'))>self.max_data_bytes:
                    raise fail(413,'Component data too large')
            except (ValueError,TypeError,RecursionError):
                raise fail(422,'Invalid component data') from None
            schema,handler=actions[request.action]
            try:
                data=schema.model_validate(request.data)
            except ValidationError:
                # Do not expose user-supplied field names, values or custom validator messages.
                raise fail(422,'Invalid component data') from None
            handler(user,data)
            return render(template,load,user,response)
        return router
