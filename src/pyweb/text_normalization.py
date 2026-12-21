import re,unicodedata
def nfc(value):return unicodedata.normalize("NFC",value)
def nfkc(value):return unicodedata.normalize("NFKC",value)
def casefold_text(value):return nfc(value).casefold()
def collapse_whitespace(value):return " ".join(value.split())
def normalize_newlines(value):return value.replace("\r\n","\n").replace("\r","\n")
def strip_marks(value):return "".join(c for c in unicodedata.normalize("NFD",value) if not unicodedata.category(c).startswith("M"))
def strip_controls(value):return "".join(c for c in value if not unicodedata.category(c).startswith("C"))
def decimal_digits(value):return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in value)
def words(value):return re.findall(r"[^\W_]+",value,flags=re.UNICODE)
def word_count(value):return len(words(value))
def utf8_length(value):return len(value.encode("utf-8"))
def truncate_utf8(value,limit):
    if type(limit) is not int or limit<0:raise ValueError("Invalid limit")
    return value.encode("utf-8")[:limit].decode("utf-8",errors="ignore")

def is_normalized(value,form="NFC"):
    return unicodedata.is_normalized(form,value)

def unicode_categories(value):
    from collections import Counter
    return dict(Counter(unicodedata.category(c) for c in value))

def has_bidi_controls(value):
    return any(c in "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069" for c in value)

def strip_bidi_controls(value):
    return "".join(c for c in value if not has_bidi_controls(c))

def require_utf8_budget(value,maximum):
    if type(maximum) is not int or maximum<0 or utf8_length(value)>maximum:raise ValueError("UTF-8 budget exceeded")
    return value

def split_utf8(value,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid byte budget")
    chunks=[];current=[];size=0
    for char in value:
        n=utf8_length(char)
        if n>maximum:raise ValueError("Character exceeds byte budget")
        if size+n>maximum:chunks.append("".join(current));current=[];size=0
        current.append(char);size+=n
    if current:chunks.append("".join(current))
    return chunks

def line_count(value):
    return len(normalize_newlines(value).splitlines())

def nonblank_lines(value):
    return tuple(line for line in normalize_newlines(value).split("\n") if line.strip())

def normalized_equal(left,right,*,ignore_case=False):
    if type(ignore_case) is not bool:raise ValueError("Invalid case policy")
    normalize=casefold_text if ignore_case else nfc
    return normalize(left)==normalize(right)

def byte_offsets(value):
    offsets=[0]
    for char in value:offsets.append(offsets[-1]+utf8_length(char))
    return tuple(offsets)

def normalize_space_separators(value):
    return ''.join(' ' if unicodedata.category(c)=='Zs' else c for c in value)

def strip_zero_width_spaces(value):
    return value.replace('\u200b','').removeprefix('\ufeff')

def strip_line_trailing_space(value):
    return '\n'.join(line.rstrip(' \t') for line in normalize_newlines(value).split('\n'))

def dedent_text(value):
    import textwrap
    return textwrap.dedent(normalize_newlines(value))

def strip_blank_edges(value):
    lines=normalize_newlines(value).split('\n')
    first=next((i for i,line in enumerate(lines) if line.strip()),len(lines))
    last=next((i for i,line in enumerate(reversed(lines)) if line.strip()),len(lines))
    return '\n'.join(lines[first:len(lines)-last])

def unicode_name_inventory(value):
    return tuple(unicodedata.name(c,None) for c in value)

def unicode_scriptless_ascii(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value) if c.isascii())

def casefold_contains(value,needle):
    return casefold_text(needle) in casefold_text(value)

def normalize_for_lookup(value):
    return collapse_whitespace(nfkc(value).casefold())

def utf8_prefix_and_rest(value, maximum):
    prefix=truncate_utf8(value,maximum)
    return prefix,value[len(prefix):]
