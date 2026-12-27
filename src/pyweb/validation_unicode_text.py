import unicodedata

def text_length(value, *, minimum=0, maximum=4096, normalization="NFC"):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:
        raise ValueError("Invalid bounds")
    if normalization not in ("NFC","NFD","NFKC","NFKD"):
        raise ValueError("Invalid normalization")
    if not isinstance(value,str): return False
    try:value.encode("utf-8")
    except UnicodeError:return False
    return minimum<=len(unicodedata.normalize(normalization,value))<=maximum

def contains_control(value, *, allow_line_breaks=False):
    if not isinstance(value,str): raise TypeError("Expected text")
    return any(unicodedata.category(c)=="Cc" and not (allow_line_breaks and c in "\n\r\t") for c in value)

def utf8_length(value,*,minimum=0,maximum=4096):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError('Invalid bounds')
    if not isinstance(value,str): return False
    try: return minimum<=len(value.encode('utf-8'))<=maximum
    except UnicodeError: return False

def is_normalized(value,form='NFC'):
    if form not in ('NFC','NFD','NFKC','NFKD'): raise ValueError('Invalid normalization')
    return isinstance(value,str) and unicodedata.is_normalized(form,value)

def normalize_text(value,form='NFC',*,max_bytes=16384):
    if form not in ('NFC','NFD','NFKC','NFKD') or type(max_bytes) is not int or not 1<=max_bytes<=1048576 or not isinstance(value,str) or len(value)>max_bytes: raise ValueError('Invalid normalization policy')
    result=unicodedata.normalize(form,value)
    if not utf8_length(result,maximum=max_bytes): raise ValueError('Normalized text exceeds budget')
    return result

def unicode_categories(value):
    if not isinstance(value,str) or len(value)>65536: raise ValueError('Invalid text')
    return frozenset(unicodedata.category(c) for c in value)

def has_format_characters(value):
    return 'Cf' in unicode_categories(value)

def has_surrogates(value):
    return 'Cs' in unicode_categories(value)

def unicode_letters(value,*,allow_marks=True):
    if type(allow_marks) is not bool: raise ValueError('Invalid mark policy')
    if not isinstance(value,str) or not value or len(value)>65536: return False
    categories=unicode_categories(value)
    return any(c.startswith('L') for c in categories) and all(c.startswith('L') or allow_marks and c.startswith('M') for c in categories)

def unicode_decimal_digits(value):
    return isinstance(value,str) and bool(value) and len(value)<=65536 and unicode_categories(value)==frozenset({'Nd'})

def single_line(value):
    return isinstance(value,str) and len(value)<=65536 and not any(unicodedata.category(c) in ('Cc','Zl','Zp','Cs') for c in value)

def require_clean_text(value,*,max_bytes=4096,allow_format=False):
    if type(allow_format) is not bool or not utf8_length(value,minimum=1,maximum=max_bytes) or contains_control(value) or has_surrogates(value) or not allow_format and has_format_characters(value): raise ValueError('Invalid text')
    return value


def unicode_digit_ascii(value):
    if not unicode_decimal_digits(value): raise ValueError('Expected decimal digits')
    return ''.join(str(unicodedata.decimal(c)) for c in value)


def unicode_casefold(value,*,maximum=4096):
    return normalize_text(normalize_text(value,'NFKC',max_bytes=maximum).casefold(),'NFKC',max_bytes=maximum)


def unicode_compare(left,right,*,maximum=4096):
    return unicode_casefold(left,maximum=maximum)==unicode_casefold(right,maximum=maximum)


def unicode_space_normalize(value,*,maximum=4096):
    return ' '.join(normalize_text(value,max_bytes=maximum).split())


def unicode_control_positions(value):
    unicode_categories(value)
    return tuple(i for i,c in enumerate(value) if unicodedata.category(c) in ('Cc','Cs'))


def unicode_category_counts(value):
    from collections import Counter
    unicode_categories(value)
    return dict(Counter(unicodedata.category(c) for c in value))


def unicode_safe_identifier(value,*,maximum=128):
    return isinstance(value,str) and bool(value) and utf8_length(value,maximum=maximum) and value.isidentifier() and is_normalized(value,'NFKC') and not has_format_characters(value)


def unicode_text_report(value):
    cats=unicode_categories(value)
    return {'codepoints':len(value),'bytes':len(value.encode()),'normalized':is_normalized(value),'categories':tuple(sorted(cats))}


def unicode_unique_texts(values,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(values,(str,bytes)): raise ValueError('Invalid inventory')
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many values')
    result={}
    for v in rows: result.setdefault(unicode_casefold(v),v)
    return tuple(result.values())


def unicode_input_rule(*,maximum=4096,allow_format=False):
    if type(maximum) is not int or not 1<=maximum<=65536 or type(allow_format) is not bool: raise ValueError('Invalid input rule')
    def validate(value):
        try: require_clean_text(value,max_bytes=maximum,allow_format=allow_format)
        except (ValueError,TypeError): return False
        return True
    return validate

def unicode_blank(value):
    return isinstance(value,str) and len(value)<=65536 and not value.strip()

def unicode_nonblank(value):
    return isinstance(value,str) and len(value)<=65536 and bool(value.strip())

def unicode_alphanumeric(value):
    return isinstance(value,str) and 0<len(value)<=65536 and all(c.isalnum() for c in value)

def unicode_mark_positions(value):
    unicode_categories(value)
    return tuple(i for i,c in enumerate(value) if unicodedata.category(c).startswith('M'))

def unicode_format_positions(value):
    unicode_categories(value)
    return tuple(i for i,c in enumerate(value) if unicodedata.category(c)=='Cf')

def unicode_bidi_controls(value):
    unicode_categories(value)
    return tuple(i for i,c in enumerate(value) if ord(c) in (0x061c,0x200e,0x200f,0x202a,0x202b,0x202c,0x202d,0x202e,0x2066,0x2067,0x2068,0x2069))

def unicode_prefix(value,prefix,*,maximum=4096):
    return unicode_casefold(value,maximum=maximum).startswith(unicode_casefold(prefix,maximum=maximum))

def unicode_suffix(value,suffix,*,maximum=4096):
    return unicode_casefold(value,maximum=maximum).endswith(unicode_casefold(suffix,maximum=maximum))

def unicode_contains(value,fragment,*,maximum=4096):
    return unicode_casefold(fragment,maximum=maximum) in unicode_casefold(value,maximum=maximum)

def unicode_clean_normalized(value,*,maximum=4096,allow_format=False):
    result=normalize_text(value,max_bytes=maximum)
    return require_clean_text(result,max_bytes=maximum,allow_format=allow_format)
