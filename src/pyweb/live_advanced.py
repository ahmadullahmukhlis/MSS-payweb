"""Opt-in reactive lifecycle, nested view fragments, streams and temporary files."""
import inspect
import json
import secrets
import time
from dataclasses import dataclass
from fastapi import Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse
from markupsafe import Markup
from pydantic import BaseModel
from sqlalchemy import BigInteger, LargeBinary, String, delete, select, update
from sqlalchemy.dialects.mysql import MEDIUMBLOB
from sqlalchemy.orm import Mapped, mapped_column
from starlette.concurrency import run_in_threadpool
from .live_components import LiveComponents, LiveModel, Instance, NAME, IDENT, SAFE, fail


class TemporaryFile(LiveModel):
    __tablename__ = 'pyweb_live_uploads'
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    instance: Mapped[str] = mapped_column(String(32), index=True)
    owner: Mapped[str] = mapped_column(String(160))
    expires: Mapped[int] = mapped_column(BigInteger, index=True)
    claimed: Mapped[str] = mapped_column(String(32), default='')
    content: Mapped[bytes] = mapped_column(LargeBinary().with_variant(MEDIUMBLOB(), 'mysql').with_variant(MEDIUMBLOB(), 'mariadb'))


@dataclass(frozen=True)
class Lifecycle:
    hydrate: object = None
    updating: object = None
    updated: object = None
    dehydrate: object = None


def _sync(fn, *args):
    result = fn(*args)
    if inspect.isawaitable(result):
        if inspect.iscoroutine(result): result.close()
        raise TypeError('Expected synchronous callback')
    return result


class AdvancedLive(LiveComponents):
    def __init__(self, *args, upload_limit=4*1024*1024, upload_ttl=600, **kwargs):
        super().__init__(*args, **kwargs)
        if type(upload_limit) is not int or not 1 <= upload_limit <= 8*1024*1024 or type(upload_ttl) is not int or not 60 <= upload_ttl <= 3600:
            raise ValueError('Invalid upload configuration')
        self.upload_limit,self.upload_ttl=upload_limit,upload_ttl
        self.options={};self.fragments={}

    def register(self, name, schema, template, mount, render, *, lifecycle=None, url_fields=(), stream=None, **kwargs):
        lifecycle=Lifecycle() if lifecycle is None else lifecycle
        if not isinstance(lifecycle,Lifecycle) or any(fn is not None and not callable(fn) for fn in vars(lifecycle).values()):raise TypeError('Invalid lifecycle')
        if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError('Invalid state schema')
        fields=tuple(url_fields)
        if len(fields)>16 or len(set(fields))!=len(fields) or any(not NAME.fullmatch(f) or f not in schema.model_fields or f not in kwargs.get('bindings',()) for f in fields):raise ValueError('URL fields must be explicit public bindings')
        if stream is not None and not callable(stream):raise TypeError('Invalid stream callback')
        super().register(name,schema,template,mount,render,**kwargs)
        self.options[name]=(lifecycle,fields,stream)

    def register_fragment(self,name,template,render,authorize):
        if not NAME.fullmatch(name) or name in self.fragments or not callable(render) or not callable(authorize):raise ValueError('Invalid fragment')
        self.fragments[name]=(self.env.from_string(template),render,authorize)

    def _hooks(self, name, phase, user, state, patch, session):
        fn=getattr(self.options[name][0],phase)
        if fn is None:return state
        result=_sync(fn,user,state,dict(patch),session)
        return self._state(self.components[name][0],result)[1]

    def _view(self,definition,user,row,state,events=()):
        _,template,_,render,_,_,_=definition
        budget=[0]
        def fragment(name, props=None, slot=''):
            budget[0]+=1
            if budget[0]>32:raise ValueError('Fragment limit exceeded')
            if name not in self.fragments:raise ValueError('Unknown fragment')
            props={} if props is None else props
            if not isinstance(props,dict) or len(props)>32 or not isinstance(slot,str):raise ValueError('Invalid fragment input')
            tmpl,context,policy=self.fragments[name]
            if _sync(policy,user,props) is not True:raise fail(403,'Forbidden fragment')
            values=dict(_sync(context,user,props));values['slot']=slot;values['fragment']=fragment
            return Markup(tmpl.render(**values))
        values=dict(_sync(render,user,state));values['fragment']=fragment
        result={'instance':row.id,'version':row.version,'html':template.render(**values),'events':list(events)}
        url={}
        for field in self.options[row.component][1]:
            value=getattr(state,field)
            if value is not None and type(value) not in (str,int,bool):raise ValueError('URL fields must be scalar')
            if type(value) is int and abs(value)>2**53-1:raise ValueError('URL integer outside safe range')
            if len(json.dumps(value))>512:raise ValueError('URL value too large')
            url[field]=value
        result['url']=url
        return result

    def _owned(self,user,name,ident,session,action):
        self._definition(user,name,action)
        if not IDENT.fullmatch(ident):raise fail(404,'Unknown instance')
        row=session.scalar(select(Instance).where(Instance.id==ident,Instance.component==name,Instance.owner==self._owner(user),Instance.expires>int(time.time())))
        if row is None:raise fail(404,'Unknown instance')
        return row

    def _store_upload(self,user,name,ident,data):
        with self.db.transaction() as session:
            row=self._owned(user,name,ident,session,'upload')
            token=secrets.token_hex(16)
            session.add(TemporaryFile(id=token,instance=ident,owner=row.owner,expires=min(row.expires,int(time.time())+self.upload_ttl),claimed='',content=data))
        return {'upload':token,'size':len(data)}

    def consume_upload(self,session,user,token):
        """Consume once in the action's own transaction; rollback restores availability."""
        if not isinstance(token,str) or not IDENT.fullmatch(token):raise fail(404,'Unknown upload')
        context=session.info.get('pyweb_live_instance')
        if context is None:raise RuntimeError('Consume within a component action')
        name,ident=context
        row=self._owned(user,name,ident,session,'upload')
        claim=secrets.token_hex(16)
        changed=session.execute(update(TemporaryFile).where(TemporaryFile.id==token,TemporaryFile.instance==ident,TemporaryFile.owner==row.owner,TemporaryFile.expires>int(time.time()),TemporaryFile.claimed=='').values(claimed=claim)).rowcount
        if changed!=1:raise fail(404,'Unknown upload')
        file=session.get(TemporaryFile,token);data=file.content;session.delete(file)
        return data

    def prune_uploads(self):
        with self.db.transaction() as session:return session.execute(delete(TemporaryFile).where(TemporaryFile.expires<=int(time.time()))).rowcount

    def _stream_state(self,user,name,ident):
        with self.db.transaction() as session:
            row=self._owned(user,name,ident,session,'stream')
            callback=self.options[name][2]
            if callback is None:raise fail(404,'Stream unavailable')
            state=self.components[name][0].model_validate_json(row.state,strict=True)
        return callback,state

    def router(self,current_user):
        router=super().router(current_user)
        @router.post('/{name}/{ident}/upload')
        async def upload(name:str,ident:str,request:Request,user=Depends(current_user)):
            def authorize():
                with self.db.transaction() as session:self._owned(user,name,ident,session,'upload')
            await run_in_threadpool(authorize)
            if request.headers.get('content-type','').split(';',1)[0].strip().lower()!='application/octet-stream':raise fail(415,'Expected binary upload')
            data=bytearray()
            async for chunk in request.stream():
                if len(data)+len(chunk)>self.upload_limit:raise fail(413,'Upload too large')
                data.extend(chunk)
            return JSONResponse(await run_in_threadpool(self._store_upload,user,name,ident,bytes(data)),headers=SAFE)

        @router.get('/{name}/{ident}/stream')
        def stream(name:str,ident:str,user=Depends(current_user)):
            callback,state=self._stream_state(user,name,ident)
            def events():
                iterator=iter(_sync(callback,user,state))
                try:
                    for index,value in enumerate(iterator):
                        if index>=64:break
                        if not isinstance(value,str) or len(value.encode('utf-8'))>8192:break
                        yield 'data: '+json.dumps(value,ensure_ascii=True)+'\n\n'
                finally:
                    close=getattr(iterator,'close',None)
                    if close:close()
            return StreamingResponse(events(),media_type='text/event-stream',headers={**SAFE,'X-Accel-Buffering':'no'})
        return router
