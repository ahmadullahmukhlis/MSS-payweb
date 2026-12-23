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

    @staticmethod
    def contains_all(value, needles):
        if isinstance(needles, str): needles = (needles,)
        return all(needle in value for needle in needles)

    @staticmethod
    def replace_first(value, search, replacement):
        return value.replace(search, replacement, 1) if search else value

    @staticmethod
    def replace_last(value, search, replacement):
        if not search or search not in value: return value
        head, _, tail = value.rpartition(search)
        return head + replacement + tail

    @staticmethod
    def remove(value, searches):
        if isinstance(searches, str): searches = (searches,)
        for search in searches:
            value = value.replace(search, '') if search else value
        return value

    @staticmethod
    def unwrap(value, prefix, suffix=None):
        suffix = prefix if suffix is None else suffix
        if prefix and value.startswith(prefix): value = value[len(prefix):]
        if suffix and value.endswith(suffix): value = value[:-len(suffix)]
        return value

    @staticmethod
    def wrap(value, prefix, suffix=None):
        return prefix + value + (prefix if suffix is None else suffix)

    @staticmethod
    def is_match(value, pattern):
        # Only '*' is a wildcard; all other characters are literal.
        if not isinstance(pattern, str): raise TypeError('Expected string pattern')
        from fnmatch import fnmatchcase
        pattern = pattern.replace('[', '[[]').replace('?', '[?]')
        return fnmatchcase(value, pattern)

    @staticmethod
    def word_limit(value, count, end='…'):
        if type(count) is not int or count < 0: raise ValueError('Invalid word count')
        matches = list(re.finditer(r'\S+', value))
        if len(matches) <= count: return value
        return (value[:matches[count - 1].end()] if count else '') + end

    @staticmethod
    def excerpt(value, phrase, radius=20, end='…'):
        if type(radius) is not int or radius < 0: raise ValueError('Invalid radius')
        if not phrase: raise ValueError('Expected nonempty phrase')
        index = value.find(phrase)
        if index < 0: return None
        start, stop = max(0, index-radius), min(len(value), index+len(phrase)+radius)
        return (end if start else '') + value[start:stop] + (end if stop < len(value) else '')

    @staticmethod
    def mask(value, character, start, length=None):
        if not isinstance(character, str) or len(character) != 1: raise ValueError('Expected one mask character')
        if type(start) is not int or (length is not None and (type(length) is not int or length < 0)): raise ValueError('Invalid mask range')
        offset = max(0, len(value)+start) if start < 0 else min(start, len(value))
        stop = len(value) if length is None else min(len(value), offset+length)
        return value[:offset] + character*(stop-offset) + value[stop:]

    @staticmethod
    def normalize(value,form='NFC'):
        if form not in ('NFC','NFD','NFKC','NFKD'): raise ValueError('Invalid normalization')
        return unicodedata.normalize(form,value)

    @staticmethod
    def ascii_fold(value):
        return unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode('ascii')

    @staticmethod
    def is_ascii(value):
        return value.isascii()

    @staticmethod
    def words(value):
        return tuple(_words(value))

    @staticmethod
    def word_count(value):
        return len(_words(value))

    @staticmethod
    def headline(value):
        return ' '.join(w[:1].upper()+w[1:].lower() for w in _words(value))

    @staticmethod
    def ucfirst(value):
        return value[:1].upper()+value[1:]

    @staticmethod
    def lcfirst(value):
        return value[:1].lower()+value[1:]

    @staticmethod
    def match_all(value,pattern,*,maximum=100):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid match budget')
        return tuple(m.group(0) for m in islice(re.finditer(pattern,value),maximum))

    @staticmethod
    def truncate_bytes(value,maximum,*,encoding='utf-8'):
        if type(maximum) is not int or maximum<0: raise ValueError('Invalid byte limit')
        if encoding!='utf-8': raise ValueError('Only UTF-8 supported')
        return value.encode(encoding)[:maximum].decode(encoding,'ignore')

    @staticmethod
    def is_blank(value):
        return not value or value.isspace()

    @staticmethod
    def strip_prefix(value, prefix):
        return value.removeprefix(prefix)

    @staticmethod
    def strip_suffix(value, suffix):
        return value.removesuffix(suffix)

    @staticmethod
    def between_last(value, start, end):
        if not start or not end:
            return ""
        head, found, _ = value.rpartition(end)
        return head.rpartition(start)[2] if found and start in head else ""

    @staticmethod
    def split_lines(value, *, keepends=False):
        if type(keepends) is not bool:
            raise TypeError("Expected boolean")
        return tuple(value.splitlines(keepends))

    @staticmethod
    def common_prefix(*values):
        from os.path import commonprefix
        if any(not isinstance(v, str) for v in values):
            raise TypeError("Expected strings")
        return commonprefix(values) if values else ""

    @staticmethod
    def common_suffix(*values):
        return Str.common_prefix(*(v[::-1] for v in values))[::-1]

    @staticmethod
    def pad_both(value, width, fill=' '):
        if type(width) is not int or not 0 <= width <= 100000 or not isinstance(fill, str) or len(fill) != 1:
            raise ValueError("Invalid padding")
        return value.center(width, fill)

    @staticmethod
    def casefold_equals(left, right):
        return unicodedata.normalize("NFC", left.casefold()) == unicodedata.normalize("NFC", right.casefold())

    @staticmethod
    def strip_diacritics(value):
        return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", value) if unicodedata.category(c) != "Mn"))
