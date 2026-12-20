import time

class StaleCache:
    def __init__(self,cache,*,clock=time.time):
        if not callable(clock):raise ValueError("Invalid clock")
        self.cache,self.clock=cache,clock
    def _now(self):
        now=self.clock()
        if type(now) not in (int,float) or not 0<=now<2**53:raise ValueError("Invalid clock")
        return now
    @staticmethod
    def _lifetime(fresh_seconds,stale_seconds):
        if type(fresh_seconds) is not int or type(stale_seconds) is not int or min(fresh_seconds,stale_seconds)<1 or fresh_seconds+stale_seconds>2592000:raise ValueError("Invalid lifetime")
    def put(self,key,value,*,fresh_seconds,stale_seconds):
        self._lifetime(fresh_seconds,stale_seconds)
        now=self._now()
        self.cache.put(key,{"value":value,"fresh_until":now+fresh_seconds,"expires":now+fresh_seconds+stale_seconds},fresh_seconds+stale_seconds)
    def read(self,key):
        record=self.cache.get(key)
        now=self._now()
        if not isinstance(record,dict) or not {"value","fresh_until","expires"}<=record.keys():return "miss",None
        fresh,expires=record["fresh_until"],record["expires"]
        if any(type(v) not in (int,float) or not 0<=v<=2**54 for v in (fresh,expires)) or fresh>=expires or now>=expires:return "miss",None
        return ("fresh" if now<fresh else "stale"),record["value"]
    def refresh(self,key,loader,*,fresh_seconds,stale_seconds,stale_on_error=False):
        self._lifetime(fresh_seconds,stale_seconds)
        if not callable(loader) or type(stale_on_error) is not bool:raise ValueError("Invalid refresh policy")
        try:value=loader()
        except Exception:
            if stale_on_error:
                state,value=self.read(key)
                if state=="stale":return value
            raise
        self.put(key,value,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
        return value
