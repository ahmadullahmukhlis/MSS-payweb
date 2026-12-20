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

    def as_dict(self):
        return {"provider":self.provider,"model":self.model,"dimensions":self.dimensions,"revision":self.revision}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)!={"provider","model","dimensions","revision"}:raise ValueError("Invalid embedding contract")
        return cls(**data)

    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.as_dict(),sort_keys=True,separators=(",",":")).encode()).hexdigest()

    def compatible(self,other):
        return isinstance(other,EmbeddingContract) and self==other

    def with_revision(self,revision):
        return EmbeddingContract(self.provider,self.model,self.dimensions,revision)

    def with_dimensions(self,dimensions):
        return EmbeddingContract(self.provider,self.model,dimensions,self.revision)

    def validate_vector(self,vector):
        import math
        if not isinstance(vector,(tuple,list)) or len(vector)!=self.dimensions:raise ValueError("Invalid vector dimensions")
        try:
            if any(type(v) not in (int,float) or not math.isfinite(v) for v in vector):raise ValueError("Invalid vector values")
        except OverflowError:raise ValueError("Invalid vector values") from None
        return tuple(float(v) for v in vector)

    def validate_vectors(self,vectors,*,limit=100):
        if type(limit) is not int or not 1<=limit<=100 or not isinstance(vectors,(tuple,list)) or len(vectors)>limit:raise ValueError("Invalid vector batch")
        return tuple(self.validate_vector(v) for v in vectors)

    def require_compatible(self,other):
        if not self.compatible(other):raise ValueError("Embedding contract mismatch")
        return other

    def collection_report(self,namespace):
        return {"collection":self.collection(namespace),"contract":self.as_dict(),"fingerprint":self.fingerprint()}

