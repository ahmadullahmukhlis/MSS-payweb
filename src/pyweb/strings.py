"""Unicode-aware string helpers with explicit, non-PHP behavior."""
import re
import secrets
import string
import unicodedata


def _words(value):
    if not isinstance(value,str):raise TypeError('Expected string')
    value=re.sub(r'(?<=[a-z0-9])(?=[A-Z])',' ',value)
    value=re.sub(r'(?<=[A-Z])(?=[A-Z][a-z])',' ',value)
    return [word for word in re.split(r'[\W_]+',value,flags=re.UNICODE) if word]


class Str:
    @staticmethod
    def snake(value):return '_'.join(word.lower() for word in _words(value))
    @staticmethod
    def kebab(value):return '-'.join(word.lower() for word in _words(value))
    @staticmethod
    def studly(value):return ''.join(word[:1].upper()+word[1:].lower() for word in _words(value))
    @staticmethod
    def camel(value):
        value=Str.studly(value)
        return value[:1].lower()+value[1:]
    @staticmethod
    def squish(value):return ' '.join(value.split())
    @staticmethod
    def slug(value):
        # Retain Unicode letters rather than stripping non-Latin scripts.
        value=unicodedata.normalize('NFKC',value).casefold()
        return '-'.join(re.findall(r'[^\W_]+',value,flags=re.UNICODE))
    @staticmethod
    def limit(value,length,end='…'):
        if type(length) is not int or length<0:raise ValueError('Invalid length')
        if len(value)<=length:return value
        return value[:length]+end
    @staticmethod
    def before(value,delimiter):return value.partition(delimiter)[0] if delimiter else value
    @staticmethod
    def after(value,delimiter):
        if not delimiter:return value
        _,sep,rest=value.partition(delimiter)
        return rest if sep else value
    @staticmethod
    def between(value,start,end):
        if not start or not end:return ''
        _,sep,rest=value.partition(start)
        if not sep:return ''
        result,sep,_=rest.partition(end)
        return result if sep else ''
    @staticmethod
    def starts_with(value,prefixes):return value.startswith(tuple(prefixes) if not isinstance(prefixes,str) else prefixes)
    @staticmethod
    def ends_with(value,suffixes):return value.endswith(tuple(suffixes) if not isinstance(suffixes,str) else suffixes)
    @staticmethod
    def contains(value,needles):
        if isinstance(needles,str):needles=(needles,)
        return any(needle in value for needle in needles)
    @staticmethod
    def random(length=32):
        if type(length) is not int or not 1<=length<=4096:raise ValueError('Invalid random string length')
        return ''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(length))

    @staticmethod
    def start(value,prefix):
        if not prefix:return value
        while value.startswith(prefix):value=value[len(prefix):]
        return prefix+value
    @staticmethod
    def finish(value,suffix):
        if not suffix:return value
        while value.endswith(suffix):value=value[:-len(suffix)]
        return value+suffix
    @staticmethod
    def before_last(value,delimiter):
        return value.rpartition(delimiter)[0] if delimiter and delimiter in value else value
    @staticmethod
    def after_last(value,delimiter):
        return value.rpartition(delimiter)[2] if delimiter and delimiter in value else value
