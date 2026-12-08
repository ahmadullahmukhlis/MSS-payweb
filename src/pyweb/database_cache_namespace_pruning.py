from sqlalchemy import select,delete
from .distributed import CacheEntry
import time

def prune_namespace(cache,*,limit=500,clock=time.time):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    prefix=cache.namespace+":"
    now=int(clock())
    with cache.db.transaction() as s:
        conditions=(CacheEntry.key.startswith(prefix,autoescape=True),CacheEntry.expires<=now)
        keys=list(s.scalars(select(CacheEntry.key).where(*conditions).order_by(CacheEntry.expires,CacheEntry.key).limit(limit)))
        if not keys:return 0
        return s.execute(delete(CacheEntry).where(CacheEntry.key.in_(keys),*conditions)).rowcount
