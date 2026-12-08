from datetime import datetime,timezone
from fastapi import APIRouter
from email.utils import format_datetime

class VersionedAPI:
    def __init__(self,app,*,prefix="/api"):
        if not isinstance(prefix,str) or not prefix.startswith("/") or prefix.endswith("/"):raise ValueError("Invalid prefix")
        self.app,self.prefix,self.versions=app,prefix,set()
    def include(self,version,router,*,sunset=None):
        if type(version) is not int or not 1<=version<=999 or version in self.versions:raise ValueError("Invalid or duplicate API version")
        if sunset is not None and (not isinstance(sunset,datetime) or sunset.utcoffset() is None):raise ValueError("Expected timezone-aware sunset")
        self.app.include_router(router,prefix=f"{self.prefix}/v{version}")
        self.versions.add(version)
        if sunset is not None:
            self.app.state.__dict__.setdefault("_pyweb_sunsets",{})
            registry=getattr(self.app.state,"api_sunsets",{})
            self.app.state.api_sunsets={**registry:f"{self.prefix}/v{version}":format_datetime(sunset.astimezone(timezone.utc),usegmt=True)}

def sunset_header(app,path):
    registry=getattr(app.state,"api_sunsets",{})
    for prefix,value in registry.items():
        if path==prefix or path.startswith(prefix+"/"):return {"Sunset":value}
    return {}
