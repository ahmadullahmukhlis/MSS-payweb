class VersionedPayloadCache:
    def __init__(self,cache,version):
        if type(version) is not int or not 1<=version<=2**31-1:raise ValueError("Invalid version")
        self.cache,self.version=cache,version
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        return self.cache.put(key,{"schema":self.version,"data":value},ttl)
    def get(self,key,default=None,*,migrate=None,ttl=60):
        if migrate is not None and not callable(migrate):raise ValueError("Invalid migration callback")
        value=self.cache.get(key)
        if not isinstance(value,dict) or set(value)!={"schema","data"} or type(value["schema"]) is not int or value["schema"]<1:return default
        old=value["schema"]
        if old==self.version:return value["data"]
        if migrate is None or old>self.version:return default
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        result=migrate(old,value["data"])
        self.put(key,result,ttl)
        return result
    def forget(self,key):return self.cache.forget(key)
