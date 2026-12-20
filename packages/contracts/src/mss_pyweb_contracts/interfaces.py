from typing import Protocol,runtime_checkable,Any

@runtime_checkable
class CacheContract(Protocol):
    def get(self,key:str,default:Any=None)->Any:...
    def put(self,key:str,value:Any,ttl:int=60)->Any:...
    def forget(self,key:str)->Any:...

@runtime_checkable
class QueueContract(Protocol):
    def dispatch(self,name:str,payload:Any=None,delay:int=0,*,session:Any=None)->Any:...

@runtime_checkable
class StorageContract(Protocol):
    def get(self,name:str)->bytes:...
    def put(self,name:str,data:bytes,*,overwrite:bool=True)->Any:...
    def delete(self,name:str)->Any:...

@runtime_checkable
class EventContract(Protocol):
    def listen(self,event:str,listener:Any)->Any:...
    def dispatch(self,event:str,payload:Any=None)->Any:...

_REQUIRED={"cache":("get","put","forget"),"queue":("dispatch",),"storage":("get","put","delete"),"events":("listen","dispatch")}

def check_contract(kind,service):
    """Check callable member presence only, not signatures or behavior."""
    if not isinstance(kind,str) or kind not in _REQUIRED:raise ValueError("Unknown service contract")
    missing=tuple(name for name in _REQUIRED[kind] if not callable(getattr(service,name,None)))
    return {"ready":not missing,"missing":missing}
