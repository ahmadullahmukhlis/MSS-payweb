from dataclasses import dataclass
import hashlib,json
@dataclass(frozen=True)
class EmbeddingContract:
    provider:str
    model:str
    dimensions:int
    revision:str="1"
    def __post_init__(self):
        if any(not isinstance(v,str) or not v or len(v)>200 for v in (self.provider,self.model,self.revision)) or type(self.dimensions) is not int or not 1<=self.dimensions<=65536:raise ValueError("Invalid embedding contract")
    def collection(self,namespace):
        if not isinstance(namespace,str) or not namespace or len(namespace)>200:raise ValueError("Invalid namespace")
        raw=json.dumps([namespace,self.provider,self.model,self.dimensions,self.revision],separators=(",",":"))
        return "embedding:"+hashlib.sha256(raw.encode()).hexdigest()
    def index(self,db,namespace):
        from .agents import PersistentVectorIndex
        return PersistentVectorIndex(db,self.collection(namespace),self.dimensions)
