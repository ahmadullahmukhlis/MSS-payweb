"""Immutable fluent string transformations using the framework's Str helpers."""
from dataclasses import dataclass
from .strings import Str

@dataclass(frozen=True)
class Stringable:
    value:str

    def __post_init__(self):
        if not isinstance(self.value,str): raise TypeError('Expected string')

    def __str__(self):
        return self.value

    def snake(self):
        return Stringable(Str.snake(self.value))

    def kebab(self):
        return Stringable(Str.kebab(self.value))

    def studly(self):
        return Stringable(Str.studly(self.value))

    def camel(self):
        return Stringable(Str.camel(self.value))

    def slug(self):
        return Stringable(Str.slug(self.value))

    def squish(self):
        return Stringable(Str.squish(self.value))

    def append(self,*values):
        return Stringable(self.value+''.join(values))

    def prepend(self,*values):
        return Stringable(''.join(values)+self.value)

    def replace(self,search,replacement,*,count=-1):
        if type(count) is not int or count < -1: raise ValueError('Invalid replacement count')
        return Stringable(self.value.replace(search,replacement,count))

    def limit(self,length,end='…'):
        return Stringable(Str.limit(self.value,length,end))

    def lower(self):
        return Stringable(self.value.lower())

    def upper(self):
        return Stringable(self.value.upper())

    def trim(self,characters=None):
        return Stringable(self.value.strip(characters))

    def before(self,delimiter):
        return Stringable(Str.before(self.value,delimiter))

    def after(self,delimiter):
        return Stringable(Str.after(self.value,delimiter))

    def between(self,start,end):
        return Stringable(Str.between(self.value,start,end))

    def mask(self,character,start,length=None):
        return Stringable(Str.mask(self.value,character,start,length))

    def split(self,separator=None,*,maxsplit=-1):
        from .collections import Collection
        return Collection(Stringable(v) for v in self.value.split(separator,maxsplit))

    def contains(self,needles):
        return Str.contains(self.value,needles)

    def when(self,condition,callback,otherwise=None):
        from .orm_tools import sync_call
        if type(condition) is not bool or not callable(callback) or otherwise is not None and not callable(otherwise): raise TypeError('Invalid conditional transform')
        action=callback if condition else otherwise
        if action is None: return self
        result=sync_call(action,self)
        if not isinstance(result,Stringable): raise TypeError('Expected Stringable')
        return result
