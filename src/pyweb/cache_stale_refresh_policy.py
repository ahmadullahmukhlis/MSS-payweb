import time

class StaleCache:
    def __init__(self,cache,*,clock=time.time):
        self.cache,self.clock=cache,clock
    def put(self,key,value,*,fresh_seconds,stale_seconds):
        if type(fresh_seconds) is not int or type(stale_seconds) is not int or fresh_seconds<1 or stale_seconds<1:raise ValueError("Invalid lifetime")
        now=self.clock()
        self.cache.put(key,{"value":value,"fresh_until":now+fresh_seconds,"expires":now+fresh_seconds+stale_seconds},fresh_seconds+stale_seconds)
    def read(self,key):
        record=self.cache.get(key)
        now=self.clock()
        if record is None or now>=record["expires"]:return "miss",None
        return ("fresh" if now<record["fresh_until"] else "stale"),record["value"]
    def refresh(self,key,loader,*,fresh_seconds,stale_seconds):
        value=loader()
        self.put(key,value,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
        return value
