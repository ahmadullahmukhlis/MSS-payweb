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

    def before_last(self, delimiter):
        return Stringable(Str.before_last(self.value, delimiter))

    def after_last(self, delimiter):
        return Stringable(Str.after_last(self.value, delimiter))

    def replace_first(self, search, replacement):
        return Stringable(Str.replace_first(self.value, search, replacement))

    def replace_last(self, search, replacement):
        return Stringable(Str.replace_last(self.value, search, replacement))

    def remove(self, searches):
        return Stringable(Str.remove(self.value, searches))

    def wrap(self, prefix, suffix=None):
        return Stringable(Str.wrap(self.value, prefix, suffix))

    def unwrap(self, prefix, suffix=None):
        return Stringable(Str.unwrap(self.value, prefix, suffix))

    def normalize(self, form='NFC'):
        return Stringable(Str.normalize(self.value, form))

    def truncate_bytes(self, maximum):
        return Stringable(Str.truncate_bytes(self.value, maximum))

    def word_limit(self, count, end='…'):
        return Stringable(Str.word_limit(self.value, count, end))

    def when(self,condition,callback,otherwise=None):
        from .orm_tools import sync_call
        if type(condition) is not bool or not callable(callback) or otherwise is not None and not callable(otherwise): raise TypeError('Invalid conditional transform')
        action=callback if condition else otherwise
        if action is None: return self
        result=sync_call(action,self)
        if not isinstance(result,Stringable): raise TypeError('Expected Stringable')
        return result

    def starts_with(self, prefixes):
        return Str.starts_with(self.value, prefixes)

    def ends_with(self, suffixes):
        return Str.ends_with(self.value, suffixes)

    def contains_all(self, needles):
        return Str.contains_all(self.value, needles)

    def is_match(self, pattern):
        return Str.is_match(self.value, pattern)

    def word_count(self):
        return Str.word_count(self.value)

    def is_ascii(self):
        return Str.is_ascii(self.value)

    def length(self):
        return len(self.value)

    def byte_length(self):
        return len(self.value.encode('utf-8'))

    def ascii_fold(self):
        return Stringable(Str.ascii_fold(self.value))

    def headline(self):
        return Stringable(Str.headline(self.value))

    def pad_left(self, width, fill=' '):
        return Stringable(Str.pad_left(self.value, width, fill))

    def pad_right(self, width, fill=' '):
        return Stringable(Str.pad_right(self.value, width, fill))

    def pad_both(self, width, fill=' '):
        return Stringable(Str.pad_both(self.value, width, fill))

    def repeat(self, count, *, maximum=1_000_000):
        return Stringable(Str.repeat(self.value, count, maximum=maximum))

    def chop_start(self, prefix):
        return Stringable(Str.chop_start(self.value, prefix))

    def chop_end(self, suffix):
        return Stringable(Str.chop_end(self.value, suffix))

    def substr(self, offset, length=None):
        return Stringable(Str.substr(self.value, offset, length))

    def reverse(self):
        return Stringable(Str.reverse(self.value))

    def swap(self, replacements):
        return Stringable(Str.swap(self.value, replacements))

    def is_blank(self):
        return Str.is_blank(self.value)

    def start(self,prefix):
        return Stringable(Str.start(self.value,prefix))

    def finish(self,suffix):
        return Stringable(Str.finish(self.value,suffix))

    def ucfirst(self):
        return Stringable(Str.ucfirst(self.value))

    def lcfirst(self):
        return Stringable(Str.lcfirst(self.value))

    def between_last(self,start,end):
        return Stringable(Str.between_last(self.value,start,end))

    def split_lines(self,*,keepends=False):
        from .collections import Collection
        return Collection(Stringable(v) for v in Str.split_lines(self.value,keepends=keepends))

    def common_prefix(self,*values):
        return Stringable(Str.common_prefix(self.value,*(v.value if isinstance(v,Stringable) else v for v in values)))

    def common_suffix(self,*values):
        if any(not isinstance(v,(str,Stringable)) for v in values):raise TypeError("Expected strings")
        return Stringable(Str.common_suffix(self.value,*(v.value if isinstance(v,Stringable) else v for v in values)))

    def casefold_equals(self,other):
        if isinstance(other,Stringable):other=other.value
        if not isinstance(other,str):raise TypeError("Expected string")
        return Str.casefold_equals(self.value,other)

    def strip_diacritics(self):
        return Stringable(Str.strip_diacritics(self.value))
