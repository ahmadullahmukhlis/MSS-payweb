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
