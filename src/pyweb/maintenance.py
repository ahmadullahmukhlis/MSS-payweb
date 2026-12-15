"""Project-local maintenance marker, checked by every HTTP request."""
from pathlib import Path
import json,os,tempfile
from starlette.responses import JSONResponse,Response

class Maintenance:
    def __init__(self,root="."):
        self.path=Path(root).resolve()/"storage/framework/maintenance.json"
    def down(self,retry_after=60):
        if type(retry_after) is not int or not 1<=retry_after<=86400:raise ValueError("Invalid Retry-After")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=self.path.parent)
        try:
            with os.fdopen(fd,"w") as stream:
                json.dump({"retry_after":retry_after},stream)
                stream.flush();os.fsync(stream.fileno())
            os.replace(name,self.path)
        finally:
            Path(name).unlink(missing_ok=True)
    def up(self):self.path.unlink(missing_ok=True)
    def status(self):
        try:
            data=json.loads(self.path.read_text(encoding="utf-8"))
            value=data["retry_after"]
            if type(value) is not int or not 1<=value<=86400:raise ValueError
            return {"active":True,"retry_after":value}
        except FileNotFoundError:return {"active":False}
        except (OSError,ValueError,KeyError,TypeError):return {"active":True,"retry_after":60}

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
