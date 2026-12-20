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

    def key_for(self,text):
        if not isinstance(text,str) or len(text.encode("utf-8"))>1048576:raise ValueError("Invalid text")
        return "embedding:"+hashlib.sha256(json.dumps([self.namespace,text],ensure_ascii=False).encode()).hexdigest()

    def cached_vector(self,text):
        vector=self.cache.get(self.key_for(text))
        return None if vector is None else list(self._validate(vector))

    def has_embedding(self,text):
        return self.cached_vector(text) is not None

    def store_embedding(self,text,vector):
        return self.cache.put(self.key_for(text),list(self._validate(vector)),self.ttl)

    def refresh_embedding(self,text):
        self.key_for(text)
        vector=list(self._validate(self.provider.embed(text)))
        self.store_embedding(text,vector)
        return vector

    def forget_embedding(self,text):
        return self.cache.forget(self.key_for(text))

    def embed_many(self,texts):
        self._batch_keys(texts)
        return {text:self.embed(text) for text in dict.fromkeys(texts)}

    def cached_many(self,texts):
        self._batch_keys(texts)
        return {text:self.cached_vector(text) for text in dict.fromkeys(texts)}

    def forget_many(self,texts):
        self._batch_keys(texts)
        return {text:self.forget_embedding(text) for text in dict.fromkeys(texts)}

    def with_namespace(self,namespace):
        return CachedEmbeddings(self.provider,self.cache,model_namespace=namespace,dimensions=self.dimensions,ttl=self.ttl)

    def _batch_keys(self,texts):
        if not isinstance(texts,(list,tuple)) or len(texts)>100:raise ValueError("Invalid embedding batch")
        return [self.key_for(text) for text in texts]
