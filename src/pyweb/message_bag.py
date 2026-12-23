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

    def fields_with_message(self, message):
        return tuple(k for k, v in self._messages.items() if message in v)

    def intersection(self, other):
        if not isinstance(other, MessageBag):
            raise TypeError("Expected MessageBag")
        return MessageBag({k: [m for m in v if m in other.get(k)]
                           for k, v in self._messages.items()})

    def subtract(self, other):
        if not isinstance(other, MessageBag):
            raise TypeError("Expected MessageBag")
        return MessageBag({k: [m for m in v if m not in other.get(k)]
                           for k, v in self._messages.items()})

    def limit_per_field(self, maximum):
        if type(maximum) is not int or maximum < 0:
            raise ValueError("Invalid message limit")
        return MessageBag({k: v[:maximum] for k, v in self._messages.items()})

    def limit_total(self, maximum):
        if type(maximum) is not int or maximum < 0:
            raise ValueError("Invalid message limit")
        from itertools import islice
        return MessageBag.from_pairs(islice(self.flatten(), maximum))

    def group_by_root(self):
        """Group dotted field paths without discarding their original names."""
        groups = {}
        for k, v in self._messages.items():
            groups.setdefault(k.split(".", 1)[0], {})[k] = v
        return {k: MessageBag(v) for k, v in groups.items()}

    def map_fields(self, callback):
        from .orm_tools import sync_call
        result = {}
        for field, messages in self._messages.items():
            key = sync_call(callback, field)
            if not isinstance(key, str) or not key:
                raise ValueError("Invalid mapped field")
            result.setdefault(key, []).extend(messages)
        return MessageBag(result)

    def filter_fields(self, predicate):
        from .orm_tools import sync_call
        result = {}
        for key, messages in self._messages.items():
            match = sync_call(predicate, key, messages)
            if type(match) is not bool:
                raise TypeError("Expected boolean predicate")
            if match:
                result[key] = messages
        return MessageBag(result)

    def to_json(self, *, maximum=65536):
        import json
        if type(maximum) is not int or not 1 <= maximum <= 1048576:
            raise ValueError("Invalid byte budget")
        raw = json.dumps(self.as_dict(), ensure_ascii=False, separators=(",", ":"))
        if len(raw.encode("utf-8")) > maximum:
            raise ValueError("Message JSON exceeds budget")
        return raw

    @classmethod
    def from_validation_error(cls, error):
        from .validation import ValidationError
        if not isinstance(error, ValidationError):
            raise TypeError("Expected ValidationError")
        return cls(error.errors)

    def last(self,field=None,default=None):
        messages=self.all() if field is None else self.get(field)
        return messages[-1] if messages else default

    def last_messages(self):
        return {k:v[-1] for k,v in self._messages.items()}

    def counts(self):
        return {k:len(v) for k,v in self._messages.items()}

    def has_message(self,field,message):
        return message in self.get(field)

    def replace_field(self,field,messages):
        values=self.as_dict()
        values[field]=messages
        return MessageBag(values)

    def remove_message(self,field,message):
        return MessageBag({k:[m for m in v if k!=field or m!=message] for k,v in self._messages.items()})

    def merge_many(self,bags,*,maximum=100):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid bag budget")
        rows=tuple(islice(bags,maximum+1))
        if len(rows)>maximum or any(not isinstance(b,MessageBag) for b in rows):
            raise ValueError("Invalid bag selection")
        result=self
        for bag in rows: result=result.merge(bag)
        return result

    def sorted_fields(self,*,reverse=False):
        if type(reverse) is not bool:
            raise ValueError("Invalid order")
        return MessageBag({k:self._messages[k] for k in sorted(self._messages,reverse=reverse)})

    def field_prefix_report(self,prefix):
        if not isinstance(prefix,str) or not prefix: raise ValueError("Invalid prefix")
        keys=tuple(k for k in self.keys() if k==prefix or k.startswith(prefix+"."))
        selected=self.only(*keys)
        return {"fields":keys,"count":selected.count(),"messages":selected.as_dict()}

    def redacted(self,fields,*,replacement="Invalid value."):
        selected=set(fields)
        if not isinstance(replacement,str) or not replacement: raise ValueError("Invalid replacement")
        return MessageBag({k:[replacement] if k in selected else v for k,v in self._messages.items()})

    def field_missing(self,fields):
        if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(f,str) for f in fields):
            raise ValueError("Invalid field selection")
        return tuple(dict.fromkeys(f for f in fields if not self.has(f)))

    def partition_fields(self,predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        yes,no={},{}
        for field,messages in self._messages.items():
            result=sync_call(predicate,field,messages)
            if type(result) is not bool:
                raise TypeError("Expected boolean predicate")
            (yes if result else no)[field]=messages
        return MessageBag(yes),MessageBag(no)

    def replace_many(self,values):
        if not isinstance(values,Mapping) or len(values)>1000:
            raise ValueError("Invalid message mapping")
        replacement=MessageBag(values)
        return MessageBag({**{k:v for k,v in self._messages.items() if k not in values},**replacement.as_dict()})

    def field_counts(self):
        return {k:len(v) for k,v in self._messages.items()}

    def group_by_message(self):
        result={}
        for field,message in self.flatten():
            result.setdefault(message,[]).append(field)
        return {message:tuple(fields) for message,fields in result.items()}

    def require_empty(self):
        if self.any():
            from .validation import ValidationError
            raise ValidationError(self.as_dict())
        return self
