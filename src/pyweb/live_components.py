"""Transactional, authenticated, server-owned reactive component instances."""
import base64
import binascii
import json
import hashlib
import re
import secrets
import time
from dataclasses import dataclass
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from jinja2 import Environment, select_autoescape
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import String, Text, BigInteger, delete, update, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}\Z')
IDENT = re.compile(r'[a-f0-9]{32}\Z')
SAFE = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}


class LiveModel(DeclarativeBase):
    pass


class Instance(LiveModel):
    __tablename__ = 'pyweb_live_instances'
    id: Mapped[str] = mapped_column(String(32),primary_key=True)
    owner: Mapped[str] = mapped_column(String(160))
    component: Mapped[str] = mapped_column(String(64))
    version: Mapped[int] = mapped_column(BigInteger)
    expires: Mapped[int] = mapped_column(BigInteger,index=True)
    state: Mapped[str] = mapped_column(Text)


class Upload(BaseModel):
    """Bounded inline bytes; no filename, MIME claim or filesystem write."""
    model_config = ConfigDict(extra='forbid',strict=True)
    content: str = Field(max_length=349528)

    @model_validator(mode='after')
    def valid_content(self):
        self.bytes()
        return self

    def bytes(self):
        try: data=base64.b64decode(self.content,validate=True)
        except (ValueError,binascii.Error):raise ValueError('Invalid file encoding') from None
        if len(data)>262144:raise ValueError('File too large')
        return data


@dataclass(frozen=True)
class Transition:
    state: BaseModel
    events: tuple = ()


class InvalidInput(Exception):
    def __init__(self,fields=()):self.fields=fields


def fail(code,detail):return HTTPException(code,detail,headers=SAFE)


def checked(schema, data):
    if not isinstance(data,dict) or set(data)-set(schema.model_fields):raise InvalidInput()
    try:return schema.model_validate(data,strict=True)
    except ValidationError as exc:
        fields=sorted({e['loc'][0] for e in exc.errors(include_input=False,include_context=False) if e['loc'] and e['loc'][0] in schema.model_fields})
        raise InvalidInput(fields) from None


def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('Duplicate key')
        out[key]=value
    return out


def invalid_constant(value):raise ValueError('Nonfinite JSON')


class LiveComponents:
    def __init__(self,db,authorize,identity,*,ttl=1800,max_body=400000,max_state=16384):
        if not callable(authorize) or not callable(identity):raise TypeError('Expected policy and identity callbacks')
        if any(type(n) is not int for n in (ttl,max_body,max_state)) or not (60<=ttl<=86400 and 1<=max_body<=1048576 and 1<=max_state<=65536):raise ValueError('Invalid component limits')
        self.db,self.authorize,self.identity=db,authorize,identity
        self.ttl,self.max_body,self.max_state=ttl,max_body,max_state
        self.components={};self.env=Environment(autoescape=select_autoescape(default=True))

    def register(self,name,schema,template,mount,render,*,bindings=(),actions=None,events=()):
        actions={} if actions is None else dict(actions)
        if not NAME.fullmatch(name) or name in self.components:raise ValueError('Invalid component name')
        if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(mount) or not callable(render):raise TypeError('Invalid component definition')
        bindings=frozenset(bindings);events=frozenset(events)
        if not bindings<=schema.model_fields.keys() or any(not NAME.fullmatch(e) for e in events):raise ValueError('Invalid bindings or events')
        for key,(inputs,handler) in actions.items():
            if not NAME.fullmatch(key) or key in ('mount','refresh','sync') or not isinstance(inputs,type) or not issubclass(inputs,BaseModel) or not callable(handler):raise ValueError('Invalid action definition')
        self.components[name]=(schema,self.env.from_string(template),mount,render,bindings,actions,events)

    def _owner(self,user):
        identity=self.identity(user)
        if type(identity) not in (int,str) or not str(identity) or len(str(identity))>150:raise fail(403,'Invalid identity')
        return hashlib.sha256((type(identity).__name__+':'+str(identity)).encode()).hexdigest()

    def _definition(self,user,name,action):
        if name not in self.components:raise fail(404,'Unknown component')
        if self.authorize(user,name,action) is not True:raise fail(403,'Forbidden component action')
        return self.components[name]

    def _state(self,schema,state):
        if not isinstance(state,schema):raise TypeError('Expected component state model')
        raw=json.dumps(state.model_dump(mode='json'),allow_nan=False,ensure_ascii=False,separators=(',',':'))
        if len(raw.encode())>self.max_state:raise fail(413,'State too large')
        return raw,schema.model_validate_json(raw,strict=True)

    def _hooks(self,name,phase,user,state,patch,session):
        return state

    def _view(self,definition,user,row,state,events=()):
        _,template,_,render,_,_,_=definition
        return {'instance':row.id,'version':row.version,'html':template.render(**render(user,state)), 'events':list(events)}

    def _mount(self,user,name):
        definition=self._definition(user,name,'mount');schema,_,mount,*_=definition
        raw,state=self._state(schema,mount(user))
        row=Instance(id=secrets.token_hex(16),owner=self._owner(user),component=name,version=0,expires=int(time.time())+self.ttl,state=raw)
        with self.db.transaction() as session:
            session.add(row);result=self._view(definition,user,row,state)
        return result

    def _act(self,user,name,ident,body):
        if not IDENT.fullmatch(ident):raise fail(404,'Unknown instance')
        if set(body)!={'version','action','patch','data'} or type(body['version']) is not int or not 0<=body['version']<2**53-1 or not isinstance(body['action'],str) or not NAME.fullmatch(body['action']) or not isinstance(body['patch'],dict) or not isinstance(body['data'],dict):raise InvalidInput()
        action=body['action'];definition=self._definition(user,name,action)
        schema,_,_,_,bindings,actions,allowed=definition
        if action not in actions and action not in ('sync','refresh'):raise fail(400,'Unknown action')
        if set(body['patch'])-bindings or (action=='refresh' and body['patch']) or (action in ('sync','refresh') and body['data']):raise InvalidInput()
        owner=self._owner(user);now=int(time.time())
        match=(Instance.id==ident,Instance.owner==owner,Instance.component==name,Instance.expires>now)
        with self.db.transaction() as session:
            changed=session.execute(update(Instance).where(*match,Instance.version==body['version']).values(version=Instance.version+1)).rowcount
            if changed!=1:
                if session.scalar(select(Instance.id).where(*match)) is None:raise fail(404,'Unknown instance')
                raise fail(409,'Stale component version')
            row=session.get(Instance,ident)
            if row.component!=name:raise fail(404,'Unknown instance')
            session.info['pyweb_live_instance']=(name,ident)
            state=checked(schema,json.loads(row.state))
            state=self._hooks(name,'hydrate',user,state,{},session)
            if body['patch']:
                state=self._hooks(name,'updating',user,state,body['patch'],session)
                state=checked(schema,{**state.model_dump(mode='json'),**body['patch']})
                state=self._hooks(name,'updated',user,state,body['patch'],session)
            events=()
            if action in actions:
                inputs,handler=actions[action]
                transition=handler(user,state,checked(inputs,body['data']),session)
                if not isinstance(transition,Transition) or not isinstance(transition.events,tuple) or len(transition.events)>16 or any(not isinstance(e,str) or e not in allowed for e in transition.events):raise TypeError('Invalid component transition')
                state,events=transition.state,transition.events
            state=self._hooks(name,'dehydrate',user,state,{},session)
            row.state,state=self._state(schema,state);row.expires=now+self.ttl
            return self._view(definition,user,row,state,events)

    def prune(self):
        with self.db.transaction() as session:return session.execute(delete(Instance).where(Instance.expires<=int(time.time()))).rowcount

    def router(self,current_user):
        router=APIRouter(prefix='/live-components',tags=['live-components'])
        @router.post('/{name}/mount')
        def mount(name:str,user=Depends(current_user)):
            return JSONResponse(self._mount(user,name),headers=SAFE)
        @router.post('/{name}/{ident}')
        async def action(name:str,ident:str,request:Request,user=Depends(current_user)):
            if request.headers.get('content-type','').split(';',1)[0].strip().lower()!='application/json':raise fail(415,'Expected JSON')
            raw=bytearray()
            async for chunk in request.stream():
                if len(raw)+len(chunk)>self.max_body:raise fail(413,'Component body too large')
                raw.extend(chunk)
            try:
                body=json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=invalid_constant)
                if not isinstance(body,dict):raise InvalidInput()
                result=await run_in_threadpool(self._act,user,name,ident,body)
            except InvalidInput as exc:return JSONResponse({'message':'Invalid component input','fields':exc.fields},status_code=422,headers=SAFE)
            except (UnicodeError,json.JSONDecodeError,RecursionError):raise fail(400,'Invalid JSON') from None
            except ValueError:raise fail(422,'Invalid component input') from None
            return JSONResponse(result,headers=SAFE)
        return router
