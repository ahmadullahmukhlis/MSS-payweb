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
