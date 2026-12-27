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
    def pad_left(value, width, fill=' '):
        """Pad to a code-point width without truncating."""
        Str._check_padding(width, fill)
        return value.rjust(width, fill)

    @staticmethod
    def pad_right(value, width, fill=' '):
        Str._check_padding(width, fill)
        return value.ljust(width, fill)

    @staticmethod
    def pad_both(value, width, fill=' '):
        Str._check_padding(width, fill)
        missing = max(0, width - len(value))
        return fill * (missing // 2) + value + fill * (missing - missing // 2)

    @staticmethod
    def _check_padding(width, fill):
        if type(width) is not int or not 0 <= width <= 1_000_000:
            raise ValueError("Invalid padding width")
        if not isinstance(fill, str) or len(fill) != 1:
            raise ValueError("Expected one padding character")

    @staticmethod
    def repeat(value, count, *, maximum=1_000_000):
        """Repeat text subject to an explicit output allocation budget."""
        if type(count) is not int or count < 0:
            raise ValueError("Invalid repeat count")
        if type(maximum) is not int or not 0 <= maximum <= 1_000_000:
            raise ValueError("Invalid output budget")
        if not value or not count:
            return ''
        if count > maximum // len(value):
            raise ValueError("Repeat output budget exceeded")
        return value * count

    @staticmethod
    def chop_start(value, prefix):
        """Remove exactly one matching prefix."""
        return value.removeprefix(prefix)

    @staticmethod
    def chop_end(value, suffix):
        """Remove exactly one matching suffix."""
        return value.removesuffix(suffix)

    @staticmethod
    def substr(value, offset, length=None):
        """Slice code points; negative offsets count from the end."""
        if type(offset) is not int or (length is not None and
                (type(length) is not int or length < 0)):
            raise ValueError("Invalid substring range")
        start = max(0, len(value) + offset) if offset < 0 else offset
        return value[start:] if length is None else value[start:start + length]

    @staticmethod
    def reverse(value):
        """Reverse Unicode code points (not grapheme clusters)."""
        return value[::-1]

    @staticmethod
    def swap(value, replacements):
        """Replace literal keys simultaneously, preferring the longest match."""
        from collections.abc import Mapping
        if not isinstance(replacements, Mapping):
            raise TypeError("Expected a replacement mapping")
        if len(replacements) > 1000:
            raise ValueError("Too many replacements")
        if any(not isinstance(k, str) or not k or not isinstance(v, str)
               for k, v in replacements.items()):
            raise ValueError("Expected nonempty string keys and string values")
        if not replacements:
            return value
        pattern = '|'.join(re.escape(k) for k in sorted(replacements, key=len, reverse=True))
        return re.sub(pattern, lambda match: replacements[match.group(0)], value)

    @staticmethod
    def is_blank(value):
        """Identify empty or Unicode whitespace-only text."""
        if not isinstance(value, str):
            raise TypeError("Expected string")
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
    def casefold_equals(left, right):
        return unicodedata.normalize("NFC", left.casefold()) == unicodedata.normalize("NFC", right.casefold())

    @staticmethod
    def strip_diacritics(value):
        return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", value) if unicodedata.category(c) != "Mn"))

    @staticmethod
    def replace_array(search, replacements, subject):
        """Consume one literal replacement per match, preserving unmatched slots."""
        if not search:
            raise ValueError("Expected a nonempty marker")
        parts = subject.split(search)
        values = iter(replacements)
        result = [parts[0]]
        for part in parts[1:]:
            result.extend((next(values, search), part))
        return "".join(result)

    @staticmethod
    def substr_replace(value, replacement, start, length=None):
        """Splice Unicode code points. A negative length reserves a suffix."""
        if type(start) is not int or (length is not None and type(length) is not int):
            raise TypeError("Expected integer offsets")
        begin = max(0, len(value) + start) if start < 0 else min(start, len(value))
        if length is None:
            end = len(value)
        elif length < 0:
            end = max(begin, len(value) + length)
        else:
            end = begin + length
        return value[:begin] + replacement + value[end:]

    @staticmethod
    def deduplicate(value, character=" "):
        """Collapse consecutive occurrences of a literal character."""
        if not isinstance(character, str) or len(character) != 1:
            raise ValueError("Expected one character")
        return re.sub(re.escape(character) + "+", lambda _: character, value)

    @staticmethod
    def word_wrap(value, width=75, separator="\n", *, cut=False):
        """Wrap each logical line independently, preserving blank lines."""
        from textwrap import TextWrapper
        if type(width) is not int or width < 1:
            raise ValueError("Expected positive width")
        wrapper = TextWrapper(width=width, break_long_words=cut, break_on_hyphens=False)
        lines = re.split(r"\r\n?|\n", value)
        return separator.join(piece for line in lines for piece in (wrapper.wrap(line) or [""]))

    @staticmethod
    def increment(value, separator="_", first=1):
        """Advance an ASCII numeric suffix or append the initial counter."""
        if not isinstance(separator, str) or type(first) is not int or first < 0:
            raise ValueError("Invalid counter configuration")
        if separator:
            prefix, marker, digits = value.rpartition(separator)
            if not marker or not digits.isascii() or not digits.isdecimal():
                return value + separator + str(first)
        else:
            prefix = value.rstrip(string.digits)
            digits = value[len(prefix):]
            if not digits:
                return value + str(first)
        return prefix + separator + str(int(digits) + 1).zfill(len(digits))
