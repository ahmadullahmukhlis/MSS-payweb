from math import isfinite
class BoundedEmbeddingProvider:
    def __init__(self,provider,*,max_bytes=16384,dimension=None):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or (dimension is not None and (type(dimension) is not int or not 1<=dimension<=8192)):raise ValueError("Invalid embedding policy")
        if not callable(getattr(provider,"embed",None)):raise TypeError("Embedding provider required")
        self.provider,self.max_bytes,self.dimension=provider,max_bytes,dimension
    def embed(self,text):
        if not isinstance(text,str) or not text.strip() or len(text)>self.max_bytes:raise ValueError("Invalid embedding input")
        try:raw=text.encode("utf-8")
        except UnicodeError:raise ValueError("Invalid embedding input") from None
        if len(raw)>self.max_bytes:raise ValueError("Invalid embedding input")
        result=self.provider.embed(text)
        if self.dimension is not None:
            if not isinstance(result,(tuple,list)) or len(result)!=self.dimension or any(type(v) not in (int,float) or not isfinite(v) for v in result):raise ValueError("Invalid embedding vector")
            return list(result)
        return result
    def complete(self,messages):return self.provider.complete(messages)
