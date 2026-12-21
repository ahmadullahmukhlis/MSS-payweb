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

    def is_empty(self):
        return not self.any()

    def has_all(self,*fields):
        return all(self.has(k) for k in fields)

    def has_any(self,*fields):
        return any(self.has(k) for k in fields)

    def only(self,*fields):
        return MessageBag({k:v for k,v in self._messages.items() if k in fields})

    def except_fields(self,*fields):
        return MessageBag({k:v for k,v in self._messages.items() if k not in fields})

    def field_count(self,field):
        return len(self.get(field))

    def first_messages(self):
        return {k:v[0] for k,v in self._messages.items()}

    def matching(self,pattern):
        from fnmatch import fnmatchcase
        if not isinstance(pattern,str) or len(pattern)>1024: raise ValueError('Invalid pattern')
        return MessageBag({k:v for k,v in self._messages.items() if fnmatchcase(k,pattern)})

    def prefix(self,prefix):
        if not isinstance(prefix,str) or not prefix: raise ValueError('Invalid prefix')
        return MessageBag({prefix+'.'+k:v for k,v in self._messages.items()})

    def format(self,template='{field}: {message}'):
        if not isinstance(template,str) or len(template)>1024: raise ValueError('Invalid format')
        return [template.replace('{field}',k).replace('{message}',v) for k,items in self._messages.items() for v in items]

    def remove(self,field,message):
        return MessageBag({k:[m for m in v if k!=field or m!=message] for k,v in self._messages.items()})

    def replace(self,field,messages):
        return MessageBag({**self.as_dict(),field:messages})

    def rename(self,field,new):
        if not self.has(field): raise KeyError(field)
        if new!=field and self.has(new): raise ValueError('Duplicate field')
        return MessageBag({new if k==field else k:v for k,v in self._messages.items()})

    def map_messages(self,callback):
        from .orm_tools import sync_call
        return MessageBag({k:[sync_call(callback,k,m) for m in v] for k,v in self._messages.items()})

    def filter_messages(self,predicate):
        from .orm_tools import sync_call
        return MessageBag({k:[m for m in v if sync_call(predicate,k,m) is True] for k,v in self._messages.items()})

    def unique_messages(self):
        return tuple(dict.fromkeys(self.all()))

    def flatten(self):
        return tuple((k,m) for k,v in self._messages.items() for m in v)

    @classmethod
    def from_pairs(cls,pairs):
        from itertools import islice
        rows=tuple(islice(pairs,5001))
        if len(rows)>5000: raise ValueError('Too many messages')
        result={}
        for field,message in rows:
            if not isinstance(field,str): raise ValueError('Invalid field')
            result.setdefault(field,[]).append(message)
        return cls(result)

    def field_summary(self):
        return {k:{'count':len(v),'first':v[0]} for k,v in self._messages.items()}

    def unprefix(self,prefix):
        if not isinstance(prefix,str) or not prefix: raise ValueError('Invalid prefix')
        marker=prefix+'.'
        return MessageBag({k[len(marker):]:v for k,v in self._messages.items() if k.startswith(marker)})
