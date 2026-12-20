from datetime import datetime,timezone
from fastapi import APIRouter
from email.utils import format_datetime
import re

class VersionedAPI:
    def __init__(self,app,*,prefix="/api"):
        if not isinstance(prefix,str) or len(prefix)>256 or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
        self.app,self.prefix,self.versions=app,prefix,set()
    def include(self,version,router,*,sunset=None):
        if type(version) is not int or not 1<=version<=999 or version in self.versions:raise ValueError("Invalid or duplicate API version")
        if not isinstance(router,APIRouter):raise TypeError("APIRouter required")
        value=None
        if sunset is not None:
            if not isinstance(sunset,datetime) or sunset.utcoffset() is None:raise ValueError("Expected timezone-aware sunset")
            value=format_datetime(sunset.astimezone(timezone.utc),usegmt=True)
        self.app.include_router(router,prefix=f"{self.prefix}/v{version}")
        self.versions.add(version)
        if value is not None:
            registry=getattr(self.app.state,"api_sunsets",{})
            self.app.state.api_sunsets={**registry:f"{self.prefix}/v{version}":value}

def sunset_header(app,path):
    registry=getattr(app.state,"api_sunsets",{})
    for prefix in sorted(registry,key=len,reverse=True):
        if path==prefix or path.startswith(prefix+"/"):return {"Sunset":registry[prefix]}
    return {}
