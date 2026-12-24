from contextlib import contextmanager
import secrets
import re

_ACQUIRE="""
local now=redis.call('TIME')
local ms=tonumber(now[1])*1000+math.floor(tonumber(now[2])/1000)
redis.call('ZREMRANGEBYSCORE',KEYS[1],'-inf',ms)
if redis.call('ZCARD',KEYS[1])>=tonumber(ARGV[1]) then
local latest=redis.call('ZREVRANGE',KEYS[1],0,0,'WITHSCORES')
if #latest>0 then redis.call('PEXPIREAT',KEYS[1],math.ceil(tonumber(latest[2]))) end
return 0
end
redis.call('ZADD',KEYS[1],ms+tonumber(ARGV[2]),ARGV[3])
local latest=redis.call('ZREVRANGE',KEYS[1],0,0,'WITHSCORES')
if #latest>0 then redis.call('PEXPIREAT',KEYS[1],math.ceil(tonumber(latest[2]))) end
return 1
"""
_RENEW="""
local now=redis.call('TIME')
local ms=tonumber(now[1])*1000+math.floor(tonumber(now[2])/1000)
redis.call('ZREMRANGEBYSCORE',KEYS[1],'-inf',ms)
local expiry=redis.call('ZSCORE',KEYS[1],ARGV[1])
if not expiry or tonumber(expiry)<=ms then
local latest=redis.call('ZREVRANGE',KEYS[1],0,0,'WITHSCORES')
if #latest>0 then redis.call('PEXPIREAT',KEYS[1],math.ceil(tonumber(latest[2]))) end
return 0
end
redis.call('ZADD',KEYS[1],ms+tonumber(ARGV[2]),ARGV[1])
local latest=redis.call('ZREVRANGE',KEYS[1],0,0,'WITHSCORES')
if #latest>0 then redis.call('PEXPIREAT',KEYS[1],math.ceil(tonumber(latest[2]))) end
return 1
"""
_COUNT="""
local now=redis.call('TIME')
local ms=tonumber(now[1])*1000+math.floor(tonumber(now[2])/1000)
redis.call('ZREMRANGEBYSCORE',KEYS[1],'-inf',ms)
local latest=redis.call('ZREVRANGE',KEYS[1],0,0,'WITHSCORES')
if #latest>0 then redis.call('PEXPIREAT',KEYS[1],math.ceil(tonumber(latest[2]))) end
return redis.call('ZCARD',KEYS[1])
"""
def semaphore_key(namespace,name):
    if not all(isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",v) for v in (namespace,name)):raise ValueError("Invalid semaphore key")
    return f"{namespace}:semaphore:{name}"

def lease_duration(seconds):
    if type(seconds) is not int or not 1<=seconds<=86400:raise ValueError("Invalid lease duration")
    return seconds*1000

def lease_token():
    return secrets.token_hex(32)

class RedisSemaphore:
    """Expiring permits, not fencing tokens; users must stop work before expiry."""
    def __init__(self,redis,name,*,capacity=1,namespace="pyweb",seconds=60):
        if type(capacity) is not int or not 1<=capacity<=10000:raise ValueError("Invalid capacity")
        self.redis=redis
        self.key=semaphore_key(namespace,name)
        self.capacity=capacity
        self.duration=lease_duration(seconds)
    def acquire(self):
        token=lease_token()
        result=self.redis.eval(_ACQUIRE,1,self.key,self.capacity,self.duration,token)
        return token if int(result)==1 else None
    def release(self,token):
        if not isinstance(token,str) or not re.fullmatch(r"[a-f0-9]{64}",token):raise ValueError("Invalid token")
        return bool(self.redis.zrem(self.key,token))
    def renew(self,token,seconds=None):
        if not isinstance(token,str) or not re.fullmatch(r"[a-f0-9]{64}",token):raise ValueError("Invalid token")
        return bool(self.redis.eval(_RENEW,1,self.key,token,self.duration if seconds is None else lease_duration(seconds)))
    def active(self):
        return int(self.redis.eval(_COUNT,1,self.key))
    def available(self):
        return max(0,self.capacity-self.active())
    def require(self):
        token=self.acquire()
        if token is None:raise TimeoutError("Semaphore unavailable")
        return token
    @contextmanager
    def permit(self):
        token=self.require()
        try:yield token
        finally:self.release(token)
