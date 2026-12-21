from collections import OrderedDict
from threading import Lock

class EventIdempotencyStore:
    """Bounded process-local record of successfully processed event IDs."""
    def __init__(self,capacity=10000):
        if type(capacity) is not int or not 1<=capacity<=1000000: raise ValueError("Invalid capacity")
        self._capacity=capacity
        self._entries=OrderedDict()
        self._lock=Lock()
    @staticmethod
    def _key(consumer,event_id):
        if any(not isinstance(v,str) or not v or len(v)>256 for v in (consumer,event_id)): raise ValueError("Invalid identity")
        return consumer,event_id
    def contains(self,consumer,event_id):
        key=self._key(consumer,event_id)
        with self._lock: return key in self._entries
    def record(self,consumer,event_id):
        key=self._key(consumer,event_id)
        with self._lock:
            if key in self._entries: return False
            self._entries[key]=None
            if len(self._entries)>self._capacity: self._entries.popitem(last=False)
            return True
    def forget(self,consumer,event_id):
        key=self._key(consumer,event_id)
        with self._lock:
            if key not in self._entries: return False
            del self._entries[key]
            return True
    def __len__(self):
        with self._lock: return len(self._entries)

    def contains_many(self,consumer,event_ids):
        if not isinstance(event_ids,(tuple,list)) or len(event_ids)>1000: raise ValueError('Invalid event selection')
        keys=tuple(self._key(consumer,i) for i in event_ids)
        with self._lock: return {i:key in self._entries for i,key in zip(event_ids,keys)}

    def record_many(self,consumer,event_ids):
        if not isinstance(event_ids,(tuple,list)) or not 1<=len(event_ids)<=1000: raise ValueError('Invalid event selection')
        keys=tuple(self._key(consumer,i) for i in event_ids)
        if len(set(keys))!=len(keys): raise ValueError('Duplicate event')
        with self._lock:
            added=[]
            for key in keys:
                if key not in self._entries: self._entries[key]=None;added.append(key[1])
            while len(self._entries)>self._capacity: self._entries.popitem(last=False)
            return tuple(added)

    def forget_many(self,consumer,event_ids):
        if not isinstance(event_ids,(tuple,list)) or len(event_ids)>1000: raise ValueError('Invalid event selection')
        keys=tuple(dict.fromkeys(self._key(consumer,i) for i in event_ids))
        with self._lock:
            found=[key for key in keys if key in self._entries]
            for key in found: del self._entries[key]
            return len(found)

    def consumer_ids(self,consumer,*,limit=1000):
        self._key(consumer,'validation')
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
        from itertools import islice
        with self._lock: return tuple(islice((i for c,i in self._entries if c==consumer),limit))

    def consumer_count(self,consumer):
        self._key(consumer,'validation')
        with self._lock: return sum(c==consumer for c,_ in self._entries)

    def forget_consumer(self,consumer):
        self._key(consumer,'validation')
        with self._lock:
            keys=[key for key in self._entries if key[0]==consumer]
            for key in keys: del self._entries[key]
            return len(keys)

    def clear(self):
        with self._lock:
            count=len(self._entries);self._entries.clear();return count

    def remaining(self):
        with self._lock: return self._capacity-len(self._entries)

    def resize(self,capacity):
        if type(capacity) is not int or not 1<=capacity<=1000000: raise ValueError('Invalid capacity')
        with self._lock:
            self._capacity=capacity;removed=[]
            while len(self._entries)>capacity: removed.append(self._entries.popitem(last=False)[0])
            return tuple(removed)

    def missing(self,consumer,event_ids):
        return tuple(i for i,present in self.contains_many(consumer,event_ids).items() if not present)

    def capacity(self):
        with self._lock: return self._capacity

    def consumers(self):
        with self._lock: return tuple(dict.fromkeys(c for c,_ in self._entries))

    def checkpoint(self):
        with self._lock: return {"capacity":self._capacity,"entries":[list(k) for k in self._entries]}

    @classmethod
    def from_checkpoint(cls,document):
        if not isinstance(document,dict) or set(document)!={"capacity","entries"} or not isinstance(document["entries"],list): raise ValueError("Invalid checkpoint")
        store=cls(document["capacity"])
        if len(document["entries"])>store._capacity: raise ValueError("Checkpoint exceeds capacity")
        keys=[]
        for row in document["entries"]:
            if not isinstance(row,(list,tuple)) or len(row)!=2: raise ValueError("Invalid checkpoint entry")
            keys.append(cls._key(*row))
        if len(set(keys))!=len(keys): raise ValueError("Duplicate checkpoint entry")
        store._entries.update((key,None) for key in keys)
        return store

    def restore(self,document):
        replacement=self.from_checkpoint(document)
        with self._lock:
            if replacement._capacity!=self._capacity: raise ValueError("Capacity mismatch")
            self._entries=replacement._entries
        return self

    def clone(self):
        return self.from_checkpoint(self.checkpoint())

    def consumer_report(self):
        from collections import Counter
        with self._lock: return dict(Counter(c for c,_ in self._entries))

    def oldest(self):
        with self._lock: return next(iter(self._entries),None)

    def newest(self):
        with self._lock: return next(reversed(self._entries),None)

    def merge_checkpoint(self,document):
        replacement=self.from_checkpoint(document)
        with self._lock:
            incoming=tuple(k for k in replacement._entries if k not in self._entries)
            if len(self._entries)+len(incoming)>self._capacity: raise ValueError("Merge exceeds capacity")
            self._entries.update((k,None) for k in incoming)
            return len(incoming)
