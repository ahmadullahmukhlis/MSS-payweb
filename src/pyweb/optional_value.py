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
