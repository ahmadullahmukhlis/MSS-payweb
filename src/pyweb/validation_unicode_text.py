import unicodedata

def text_length(value, *, minimum=0, maximum=4096, normalization="NFC"):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:
        raise ValueError("Invalid bounds")
    if normalization not in ("NFC","NFD","NFKC","NFKD"):
        raise ValueError("Invalid normalization")
    if not isinstance(value,str): return False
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
