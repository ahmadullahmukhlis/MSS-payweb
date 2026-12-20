from time import monotonic
from redis.exceptions import RedisError

def redis_health(client,*,clock=monotonic):
    if not callable(getattr(client,"ping",None)) or not callable(clock):raise TypeError("Redis client and clock required")
    start=clock()
    try:ok=client.ping() is True
    except RedisError:return {"ready":False,"elapsed_ms":None}
    elapsed=clock()-start
    import math
    if not math.isfinite(elapsed) or elapsed<0:raise ValueError("Invalid clock")
    return {"ready":ok,"elapsed_ms":elapsed*1000}
