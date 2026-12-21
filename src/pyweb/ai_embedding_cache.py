"""Local bounded embedding cache with explicit provider/model namespace."""
import hashlib,math,threading,time
from collections import OrderedDict
class EmbeddingCache:
    def __init__(self,provider,*,namespace,dimensions,max_entries=256,ttl_seconds=None):
        if not callable(getattr(provider,"embed",None)) or not isinstance(namespace,str) or not 1<=len(namespace)<=128:raise ValueError("Trusted provider namespace required")
        if type(dimensions) is not int or not 1<=dimensions<=4096 or type(max_entries) is not int or not 1<=max_entries<=4096:raise ValueError("Invalid cache budget")
        if ttl_seconds is not None and (type(ttl_seconds) not in (int,float) or not 0<ttl_seconds<=86400):raise ValueError("Invalid cache TTL")
        self.ttl_seconds=ttl_seconds
        self.provider,self.namespace,self.dimensions,self.max_entries=provider,namespace,dimensions,max_entries
        self._data=OrderedDict();self._lock=threading.Lock();self._generation=0;self._expires={};self._hits=0;self._misses=0
    def embed(self,text):
        if not isinstance(text,str) or not text.strip() or len(text.encode())>65536:raise ValueError("Invalid input")
        key=hashlib.sha256((self.namespace+"\0"+text).encode()).digest()
        with self._lock:
            if key in self._data:
                if self.ttl_seconds is None or time.monotonic()<self._expires[key]:
                    self._hits+=1
                    self._data.move_to_end(key);return list(self._data[key])
                del self._data[key];self._expires.pop(key,None)
            self._misses+=1
            generation=self._generation
        value=self.provider.embed(text)
        try:
            if not isinstance(value,(list,tuple)) or len(value)!=self.dimensions or any(type(v) not in (int,float) or not math.isfinite(v) for v in value):raise ValueError("Invalid embedding")
        except OverflowError:raise ValueError("Invalid embedding") from None
        result=tuple(float(v) for v in value)
        with self._lock:
            if generation!=self._generation:return list(result)
            self._data[key]=result;self._data.move_to_end(key)
            if self.ttl_seconds is not None:self._expires[key]=time.monotonic()+self.ttl_seconds
            while len(self._data)>self.max_entries:
                evicted,_=self._data.popitem(last=False);self._expires.pop(evicted,None)
        return list(result)
    def contains(self,text):
        """Check whether an unexpired embedding exists without changing cache metrics."""
        if not isinstance(text,str) or not text.strip() or len(text.encode())>65536:raise ValueError("Invalid input")
        key=hashlib.sha256((self.namespace+"\0"+text).encode()).digest()
        with self._lock:
            return key in self._data and (self.ttl_seconds is None or time.monotonic()<self._expires[key])

    def resize(self,capacity):
        """Change capacity under lock and evict the oldest entries first."""
        if type(capacity) is not int or not 1<=capacity<=4096:raise ValueError("Invalid cache capacity")
        with self._lock:
            self.max_entries=capacity
            removed=0
            while len(self._data)>capacity:
                key,_=self._data.popitem(last=False)
                self._expires.pop(key,None)
                removed+=1
            return removed

    def stats(self):
        """Process-local counters; misses count lookup attempts, including provider failures."""
        with self._lock:
            return {"hits":self._hits,"misses":self._misses,"entries":len(self._data),"capacity":self.max_entries}

    def reset_stats(self):
        """Return the preceding interval counters and reset them under the same lock."""
        with self._lock:
            previous={"hits":self._hits,"misses":self._misses,"entries":len(self._data),"capacity":self.max_entries}
            self._hits=self._misses=0
            return previous

    def prune_expired(self,*,limit=256):
        """Remove expired cached entries, without calling the provider."""
        if type(limit) is not int or not 1<=limit<=4096:raise ValueError("Invalid prune limit")
        with self._lock:
            now=time.monotonic()
            expired=[]
            for key,deadline in self._expires.items():
                if deadline<=now:
                    expired.append(key)
                    if len(expired)==limit:break
            for key in expired:
                self._data.pop(key,None)
                self._expires.pop(key,None)
            return len(expired)

    def clear(self):
        with self._lock:
            self._generation+=1
            self._data.clear();self._expires.clear()

    def peek(self,text):
        if not isinstance(text,str) or not text.strip() or len(text.encode())>65536: raise ValueError('Invalid input')
        key=hashlib.sha256((self.namespace+'\0'+text).encode()).digest()
        with self._lock:
            if key not in self._data or (self.ttl_seconds is not None and time.monotonic()>=self._expires[key]): return None
            return list(self._data[key])

    def forget(self,text):
        if not isinstance(text,str) or not text.strip() or len(text.encode())>65536: raise ValueError('Invalid input')
        key=hashlib.sha256((self.namespace+'\0'+text).encode()).digest()
        with self._lock:
            self._generation+=1
            found=key in self._data
            self._data.pop(key,None);self._expires.pop(key,None)
            return found

    def embed_many(self,texts):
        if not isinstance(texts,(tuple,list)) or len(texts)>100 or any(not isinstance(t,str) or not t.strip() or len(t.encode())>65536 for t in texts): raise ValueError('Invalid embedding batch')
        return [self.embed(t) for t in texts]

    def contains_many(self,texts):
        if not isinstance(texts,(tuple,list)) or len(texts)>100: raise ValueError('Invalid batch')
        return {t:self.contains(t) for t in texts}

    def hit_rate(self):
        with self._lock:
            total=self._hits+self._misses
            return self._hits/total if total else 0.0

    def remaining(self):
        with self._lock: return self.max_entries-len(self._data)

    def ttl(self,text):
        if not isinstance(text,str) or not text.strip() or len(text.encode())>65536: raise ValueError('Invalid input')
        key=hashlib.sha256((self.namespace+'\0'+text).encode()).digest()
        with self._lock:
            if key not in self._data: return 0
            if self.ttl_seconds is None: return None
            return max(0,self._expires[key]-time.monotonic())

    def with_namespace(self,namespace):
        return type(self)(self.provider,namespace=namespace,dimensions=self.dimensions,max_entries=self.max_entries,ttl_seconds=self.ttl_seconds)

    def with_capacity(self,max_entries):
        return type(self)(self.provider,namespace=self.namespace,dimensions=self.dimensions,max_entries=max_entries,ttl_seconds=self.ttl_seconds)

    def warm(self,texts):
        self.embed_many(texts)
        return self.contains_many(texts)
