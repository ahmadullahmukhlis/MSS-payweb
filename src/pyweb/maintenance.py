"""Project-local maintenance marker, checked by every HTTP request."""
from pathlib import Path
import json,os,tempfile,time
from starlette.responses import JSONResponse,Response

class Maintenance:
    def __init__(self,root="."):
        self.path=Path(root).resolve()/"storage/framework/maintenance.json"
    def down(self,retry_after=60,*,duration=None):
        if type(retry_after) is not int or not 1<=retry_after<=86400:raise ValueError("Invalid Retry-After")
        if duration is not None and (type(duration) is not int or not 1<=duration<=604800):raise ValueError("Invalid maintenance duration")
        data={"retry_after":retry_after}
        if duration is not None:data["expires_at"]=int(time.time())+duration
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=self.path.parent)
        try:
            with os.fdopen(fd,"w") as stream:
                json.dump(data,stream)
                stream.flush();os.fsync(stream.fileno())
            os.replace(name,self.path)
        finally:
            Path(name).unlink(missing_ok=True)
    def up(self):self.path.unlink(missing_ok=True)
    def is_down(self):
        """Return the effective maintenance state, including expiry."""
        return self.status()["active"]

    def status(self, *, now=None):
        import math
        if now is not None and (type(now) not in (int,float) or not 0 <= now < 2**53 or not math.isfinite(now)):
            raise ValueError('Invalid maintenance clock')
        try:
            with self.path.open("rb") as stream:
                raw=stream.read(4097)
            if len(raw)>4096:raise ValueError("Maintenance marker too large")
            def unique_pairs(items):
                result={}
                for key,value in items:
                    if key in result:raise ValueError("Duplicate maintenance marker field")
                    result[key]=value
                return result
            data=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_pairs)
            if not isinstance(data,dict) or not set(data)<={"retry_after","expires_at"}:raise ValueError("Invalid maintenance marker")
            value=data["retry_after"]
            if type(value) is not int or not 1<=value<=86400:raise ValueError
            if "expires_at" in data:
                expiry=data["expires_at"]
                if type(expiry) is not int or not 0<=expiry<2**63:raise ValueError
                remaining=expiry-(time.time() if now is None else now)
                if remaining<=0:return {"active":False}
                import math
                value=min(value,max(1,math.ceil(remaining)))
            return {"active":True,"retry_after":value}
        except FileNotFoundError:return {"active":False}
        except (OSError,ValueError,KeyError,TypeError,RecursionError):return {"active":True,"retry_after":60}

    def is_up(self):
        return not self.is_down()

    def retry_after(self):
        return self.status().get('retry_after')

    def status_at(self,when):
        from datetime import datetime
        if not isinstance(when,datetime) or when.tzinfo is None or when.utcoffset() is None: raise ValueError('Aware datetime required')
        return self.status(now=when.timestamp())

    def is_down_at(self,when):
        return self.status_at(when)['active']

    def down_until(self,when,retry_after=60):
        from datetime import datetime,timezone
        from math import ceil
        if not isinstance(when,datetime) or when.tzinfo is None or when.utcoffset() is None: raise ValueError('Aware datetime required')
        duration=ceil((when-datetime.now(timezone.utc)).total_seconds())
        if not 1<=duration<=604800: raise ValueError('Invalid maintenance deadline')
        self.down(retry_after=retry_after,duration=duration)

    def response_headers(self):
        state=self.status()
        return {'Retry-After':str(state['retry_after']),'Cache-Control':'no-store'} if state['active'] else {}

    def http_response(self,method='GET'):
        from starlette.responses import JSONResponse,Response
        state=self.status()
        if not state['active']: return None
        headers={'Retry-After':str(state['retry_after']),'Cache-Control':'no-store'}
        if method.upper()=='HEAD': return Response(status_code=503,headers=headers)
        return JSONResponse({'message':'Service unavailable'},status_code=503,headers=headers)

    def require_up(self):
        if self.is_down():
            from starlette.exceptions import HTTPException
            raise HTTPException(status_code=503,detail='Service unavailable',headers=self.response_headers())

    def websocket_close(self):
        if self.is_down(): return {'type':'websocket.close','code':1013}
        return None

    def status_payload(self):
        state=self.status()
        return {'available':not state['active'],'retry_after':state.get('retry_after')}

    def marker_exists(self):
        return self.path.is_file()

    def status_code(self):
        return 503 if self.is_down() else 200

    def available_at(self,when):
        return not self.status_at(when)['active']

    def readiness_check(self):
        return self.is_up()

    def health_response(self,*,method='GET'):
        state=self.status()
        headers={'Cache-Control':'no-store'}
        if state['active']: headers['Retry-After']=str(state['retry_after'])
        code=503 if state['active'] else 200
        return Response(status_code=code,headers=headers) if method.upper()=='HEAD' else JSONResponse({'ready':not state['active']},status_code=code,headers=headers)

    def require_down(self):
        if self.is_up(): raise RuntimeError('Maintenance required')
        return self

    def retry_deadline(self,*,now=None):
        from datetime import datetime,timezone,timedelta
        now=datetime.now(timezone.utc) if now is None else now
        state=self.status_at(now)
        return now.astimezone(timezone.utc)+timedelta(seconds=state['retry_after']) if state['active'] else None

    def run_if_available(self,callback,*args,**kwargs):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        self.require_up()
        return sync_call(callback,*args,**kwargs)

    def run_if_down(self,callback,*args,**kwargs):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        self.require_down()
        return sync_call(callback,*args,**kwargs)

    def status_report(self,*,now=None):
        state=self.status(now=now)
        return {'available':not state['active'],'marker_exists':self.marker_exists(),'http_status':503 if state['active'] else 200,'retry_after':state.get('retry_after')}


class MaintenanceMiddleware:
    def __init__(self,app,maintenance):
        self.app=app;self.maintenance=maintenance
    async def __call__(self,scope,receive,send):
        if scope["type"] in ("http","websocket"):
            state=self.maintenance.status()
            if state["active"]:
                if scope["type"]=="websocket":
                    await send({"type":"websocket.close","code":1013})
                else:
                    headers={"Retry-After":str(state["retry_after"]),"Cache-Control":"no-store"}
                    response=Response(status_code=503,headers=headers) if scope.get("method")=="HEAD" else JSONResponse({"detail":"Service temporarily unavailable"},status_code=503,headers=headers)
                    await response(scope,receive,send)
                return
        await self.app(scope,receive,send)
