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
