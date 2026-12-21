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

    def vector_norm(self,vector):
        from math import hypot,isfinite
        result=hypot(*self.validate_vector(vector))
        if not isfinite(result): raise ValueError('Vector norm overflow')
        return result

    def normalize_vector(self,vector):
        rows=self.validate_vector(vector);norm=self.vector_norm(rows)
        if norm==0: raise ValueError('Zero vector')
        return tuple(v/norm for v in rows)

    def cosine_similarity(self,left,right):
        from math import fsum
        a,b=map(self.normalize_vector,(left,right))
        return max(-1.0,min(1.0,fsum(x*y for x,y in zip(a,b))))

    def euclidean_distance(self,left,right):
        from math import dist,isfinite
        value=dist(self.validate_vector(left),self.validate_vector(right))
        if not isfinite(value): raise ValueError('Distance overflow')
        return value

    def require_nonzero(self,vector):
        rows=self.validate_vector(vector)
        if not any(rows): raise ValueError('Zero vector')
        return rows

    def vector_digest(self,vector):
        import struct
        rows=self.validate_vector(vector)
        return hashlib.sha256(b''.join(struct.pack('>d',v) for v in rows)).hexdigest()

    def unique_vectors(self,vectors,*,limit=100):
        rows=self.validate_vectors(vectors,limit=limit)
        return tuple(dict.fromkeys(rows))

    def vector_report(self,vector):
        rows=self.validate_vector(vector)
        return {'dimensions':len(rows),'norm':self.vector_norm(rows),'nonzero':sum(v!=0 for v in rows)}

    def rank_vectors(self,query,vectors,*,limit=100):
        rows=self.validate_vectors(vectors,limit=limit);query=self.require_nonzero(query)
        return tuple(sorted(((i,self.cosine_similarity(query,v)) for i,v in enumerate(rows)),key=lambda x:(-x[1],x[0])))

    def contract_changes(self,other):
        if not isinstance(other,EmbeddingContract): raise TypeError('Expected contract')
        a,b=self.as_dict(),other.as_dict()
        return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}
