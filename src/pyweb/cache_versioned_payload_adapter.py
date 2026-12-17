class VersionedPayloadCache:
    def __init__(self,cache,version):
        if type(version) is not int or version<1:raise ValueError("Invalid version")
        self.cache,self.version=cache,version
    def put(self,key,value,ttl=60):
        return self.cache.put(key,{"schema":self.version,"data":value},ttl)
    def get(self,key,default=None):
        value=self.cache.get(key)
        if not isinstance(value,dict) or value.get("schema")!=self.version or "data" not in value:return default
        return value["data"]
    def forget(self,key):return self.cache.forget(key)

    def pack(self,value):
        return {"schema":self.version,"data":value}

    def payload_version(self,key):
        raw=self.cache.get(key)
        if not isinstance(raw,dict) or type(raw.get("schema")) is not int or raw["schema"]<1 or "data" not in raw:return None
        return raw["schema"]

    def contains(self,key):
        return self.payload_version(key)==self.version

    def with_version(self,version):
        return VersionedPayloadCache(self.cache,version)

    def get_many(self,keys,default=None):
        self._validate_keys(keys)
        return {key:self.get(key,default) for key in keys}

    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or type(ttl) is not int or ttl<1:raise ValueError("Invalid batch")
        self._validate_keys(list(values))
        return {k:self.put(k,v,ttl) for k,v in values.items()}

    def forget_many(self,keys):
        self._validate_keys(keys)
        return {key:self.forget(key) for key in keys}

    def versions(self,keys):
        self._validate_keys(keys)
        return {key:self.payload_version(key) for key in keys}

    def stale_keys(self,keys):
        return tuple(k for k,v in self.versions(keys).items() if v is not None and v!=self.version)

    def migrate(self,key,previous,transform,*,ttl=60):
        if type(previous) is not int or not 1<=previous<self.version or not callable(transform) or type(ttl) is not int or ttl<1:raise ValueError("Invalid migration")
        raw=self.cache.get(key)
        if not isinstance(raw,dict) or type(raw.get("schema")) is not int or raw["schema"]!=previous or "data" not in raw:return False
        self.put(key,transform(raw["data"]),ttl)
        return True

    @staticmethod
    def _validate_keys(keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
