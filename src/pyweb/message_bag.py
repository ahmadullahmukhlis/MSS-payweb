"""Immutable field-message collection for validated application errors."""
from collections.abc import Mapping
from types import MappingProxyType

class MessageBag:
    def __init__(self,messages=None):
        values={} if messages is None else messages
        if not isinstance(values,Mapping) or len(values)>1000:
            raise ValueError('Invalid error mapping')
        result={}; count=0
        for field,items in values.items():
            if not isinstance(field,str) or not 1<=len(field)<=1024 or not isinstance(items,(tuple,list)) or any(not isinstance(m,str) or not 1<=len(m)<=2048 for m in items):
                raise ValueError('Invalid field messages')
            count+=len(items)
            if count>5000: raise ValueError('Too many messages')
            if items: result[field]=tuple(dict.fromkeys(items))
        self._messages=MappingProxyType(result)

    def all(self):
        return [m for messages in self._messages.values() for m in messages]

    def get(self,field):
        return self._messages.get(field,())

    def first(self,field=None,default=None):
        messages=self.all() if field is None else self.get(field)
        return messages[0] if messages else default

    def has(self,field):
        return bool(self.get(field))

    def count(self):
        return sum(map(len,self._messages.values()))

    def keys(self):
        return tuple(self._messages)

    def any(self):
        return bool(self._messages)

    def as_dict(self):
        return {k:list(v) for k,v in self._messages.items()}

    def add(self,field,message):
        return self.merge(MessageBag({field:[message]}))

    def merge(self,other):
        if not isinstance(other,MessageBag): raise TypeError('Expected MessageBag')
        values=self.as_dict()
        for field,messages in other._messages.items():
            values.setdefault(field,[]).extend(messages)
        return MessageBag(values)
