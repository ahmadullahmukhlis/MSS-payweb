"""Explicit null-aware access and composition; exceptions are not swallowed."""
from dataclasses import dataclass
from collections.abc import Mapping

@dataclass(frozen=True)
class OptionalValue:
    value:object=None

    def present(self):
        return self.value is not None

    def empty(self):
        return self.value is None

    def get(self,default=None):
        return self.value if self.present() else default

    def require(self):
        if self.empty(): raise LookupError('Optional value is absent')
        return self.value

    def map(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        return OptionalValue(sync_call(callback,self.value)) if self.present() else self

    def flat_map(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        if self.empty(): return self
        result=sync_call(callback,self.value)
        if not isinstance(result,OptionalValue): raise TypeError('Expected OptionalValue')
        return result

    def filter(self,predicate):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError('Expected predicate')
        if self.empty(): return self
        result=sync_call(predicate,self.value)
        if type(result) is not bool: raise TypeError('Expected boolean predicate')
        return self if result else OptionalValue()

    def or_else(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        return self.value if self.present() else sync_call(callback)

    def item(self,key):
        if self.empty(): return self
        if isinstance(self.value,Mapping):
            return OptionalValue(self.value.get(key))
        if isinstance(self.value,(tuple,list)) and type(key) is int:
            return OptionalValue(self.value[key]) if -len(self.value)<=key<len(self.value) else OptionalValue()
        raise TypeError('Expected mapping or indexed sequence')

    def tap(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        if self.present(): sync_call(callback,self.value)
        return self

    def or_value(self,default):
        return self if self.present() else OptionalValue(default)

    def or_optional(self,other):
        if not isinstance(other,OptionalValue): raise TypeError('Expected OptionalValue')
        return self if self.present() else other

    def zip(self,other):
        if not isinstance(other,OptionalValue): raise TypeError('Expected OptionalValue')
        return OptionalValue((self.value,other.value)) if self.present() and other.present() else OptionalValue()

    def zip_with(self,other,fn):
        from .orm_tools import sync_call
        if not callable(fn): raise TypeError('Expected callback')
        return self.zip(other).map(lambda pair:sync_call(fn,*pair))

    def match(self,present,empty):
        from .orm_tools import sync_call
        if not callable(present) or not callable(empty): raise TypeError('Expected callbacks')
        return sync_call(present,self.value) if self.present() else sync_call(empty)

    def exists(self,predicate):
        return self.filter(predicate).present()

    def forall(self,predicate):
        if not callable(predicate): raise TypeError('Expected predicate')
        return self.empty() or self.exists(predicate)

    def to_list(self):
        return [self.value] if self.present() else []

    def path(self,*keys):
        result=self
        for key in keys: result=result.item(key)
        return result

    def require_with(self,error_factory):
        from .orm_tools import sync_call
        if not callable(error_factory): raise TypeError('Expected exception factory')
        if self.present(): return self.value
        error=sync_call(error_factory)
        if not isinstance(error,Exception): raise TypeError('Expected exception')
        raise error

    @classmethod
    def sequence(cls,values):
        if not isinstance(values,(list,tuple)) or len(values)>1000 or any(not isinstance(v,cls) for v in values): raise ValueError('Invalid optional sequence')
        return cls(tuple(v.value for v in values)) if all(v.present() for v in values) else cls()

    @classmethod
    def traverse(cls,values,callback):
        from .orm_tools import sync_call
        if not isinstance(values,(tuple,list)) or len(values)>1000 or not callable(callback): raise ValueError('Invalid traversal')
        result=[]
        for v in values:
            item=sync_call(callback,v)
            if not isinstance(item,cls): raise TypeError('Expected OptionalValue')
            if item.empty(): return cls()
            result.append(item.value)
        return cls(tuple(result))

    @classmethod
    def first_present(cls,values):
        if not isinstance(values,(list,tuple)) or len(values)>1000 or any(not isinstance(v,cls) for v in values): raise ValueError('Invalid optional selection')
        return next((v for v in values if v.present()),cls())

    @classmethod
    def when(cls,condition,value):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return cls(value) if condition else cls()

    def or_compute(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        return self if self.present() else OptionalValue(sync_call(callback))

    def filter_not(self,predicate):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError('Expected predicate')
        def negate(v):
            result=sync_call(predicate,v)
            if type(result) is not bool: raise TypeError('Expected boolean')
            return not result
        return self.filter(negate)

    def flatten(self):
        if self.empty(): return self
        if not isinstance(self.value,OptionalValue): raise TypeError('Expected nested optional')
        return self.value

    def to_mapping(self,key):
        if not isinstance(key,str) or not key: raise ValueError('Invalid key')
        return {key:self.value} if self.present() else {}

    def unzip(self):
        if self.empty(): return OptionalValue(),OptionalValue()
        if not isinstance(self.value,(tuple,list)) or len(self.value)!=2: raise TypeError('Expected pair')
        return OptionalValue(self.value[0]),OptionalValue(self.value[1])

    def map_or(self,default,callback):
        return self.map(callback).get(default)

    def or_else_optional(self, callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        if self.present():
            return self
        result = sync_call(callback)
        if not isinstance(result, OptionalValue):
            raise TypeError("Expected OptionalValue")
        return result

    def tap_empty(self, callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        if self.empty():
            sync_call(callback)
        return self

    def map_if(self, predicate, callback):
        if not callable(predicate) or not callable(callback):
            raise TypeError("Expected callbacks")
        return self.map(callback) if self.exists(predicate) else self

    def of_type(self, expected):
        if not isinstance(expected, type):
            raise TypeError("Expected type")
        return self.filter(lambda value: type(value) is expected)

    def to_tuple(self):
        return (self.value,) if self.present() else ()

    def to_collection(self):
        from .collections import Collection
        return Collection(self.to_tuple())

    def fold(self, initial, reducer):
        from .orm_tools import sync_call
        if not callable(reducer):
            raise TypeError("Expected reducer")
        return sync_call(reducer, initial, self.value) if self.present() else initial

    @classmethod
    def from_mapping(cls, mapping, key):
        if not isinstance(mapping, Mapping):
            raise TypeError("Expected mapping")
        return cls(mapping.get(key))

    @classmethod
    def collect_present(cls, values):
        if not isinstance(values, (list, tuple)) or len(values) > 1000 or any(not isinstance(v, cls) for v in values):
            raise ValueError("Invalid optional sequence")
        return tuple(v.value for v in values if v.present())

    @classmethod
    def exactly_one(cls, values):
        present = cls.collect_present(values)
        if len(present) > 1:
            raise ValueError("Multiple present values")
        return cls(present[0]) if present else cls()

    async def map_async(self,callback):
        from inspect import isawaitable
        if not callable(callback): raise TypeError("Expected callback")
        if self.empty(): return self
        result=callback(self.value)
        return OptionalValue(await result if isawaitable(result) else result)

    async def flat_map_async(self,callback):
        result=await self.map_async(callback)
        if self.empty(): return self
        if not isinstance(result.value,OptionalValue):
            raise TypeError("Expected OptionalValue")
        return result.value

    async def filter_async(self,predicate):
        if not callable(predicate): raise TypeError("Expected predicate")
        if self.empty(): return self
        decision=(await self.map_async(predicate)).value
        if type(decision) is not bool: raise TypeError("Expected boolean predicate")
        return self if decision else OptionalValue()

    async def or_compute_async(self,callback):
        from inspect import isawaitable
        if not callable(callback): raise TypeError("Expected callback")
        if self.present(): return self
        result=callback()
        return OptionalValue(await result if isawaitable(result) else result)

    def contains(self,value):
        return self.present() and type(self.value) is type(value) and self.value==value

    def require_type(self,kind):
        if not isinstance(kind,type): raise TypeError("Expected type")
        result=self.require()
        if type(result) is not kind: raise TypeError("Unexpected optional value type")
        return result

    def recover_empty(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError("Expected callback")
        if self.present(): return self
        result=sync_call(callback)
        if not isinstance(result,OptionalValue): raise TypeError("Expected OptionalValue")
        return result

    @classmethod
    def from_predicate(cls,value,predicate):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError("Expected predicate")
        result=sync_call(predicate,value)
        if type(result) is not bool: raise TypeError("Expected boolean predicate")
        return cls(value) if result else cls()

    @classmethod
    def zip_many(cls,values,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError("Expected callback")
        return cls.sequence(values).map(lambda selected:sync_call(callback,*selected))

    @classmethod
    async def traverse_async(cls,values,callback):
        from inspect import isawaitable
        if not isinstance(values,(list,tuple)) or len(values)>1000 or not callable(callback):
            raise ValueError("Invalid traversal")
        result=[]
        for value in values:
            item=callback(value)
            item=await item if isawaitable(item) else item
            if not isinstance(item,cls): raise TypeError("Expected OptionalValue")
            if item.empty(): return cls()
            result.append(item.value)
        return cls(tuple(result))
