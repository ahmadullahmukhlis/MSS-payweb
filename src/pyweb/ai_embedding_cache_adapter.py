import hashlib,json,math

class CachedEmbeddings:
    def __init__(self,provider,cache,*,model_namespace,dimensions,ttl=300):
        if not isinstance(model_namespace,str) or not model_namespace or type(dimensions) is not int or not 1<=dimensions<=65536 or type(ttl) is not int or ttl<1:raise ValueError("Invalid embedding configuration")
        self.provider,self.cache,self.namespace,self.dimensions,self.ttl=provider,cache,model_namespace,dimensions,ttl
    def _validate(self,vector):
        if not isinstance(vector,list) or len(vector)!=self.dimensions or any(type(v) not in (int,float) or not math.isfinite(v) for v in vector):raise ValueError("Invalid embedding")
        return vector
    def embed(self,text):
        if not isinstance(text,str) or len(text.encode())>1048576:raise ValueError("Invalid text")
        key="embedding:"+hashlib.sha256(json.dumps([self.namespace,text],ensure_ascii=False).encode()).hexdigest()
        vector=self.cache.get(key)
        if vector is None:
            vector=self._validate(self.provider.embed(text))
            self.cache.put(key,list(vector),self.ttl)
        return list(self._validate(vector))
    def complete(self,messages):return self.provider.complete(messages)
