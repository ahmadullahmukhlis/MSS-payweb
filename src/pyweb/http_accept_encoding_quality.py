import re
from decimal import Decimal
_TOKEN=re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
_Q=re.compile(r'(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)')

def encoding_parse(header):
    result={}
    if not header.strip(): return result
    for entry in header.split(','):
        parts=[p.strip() for p in entry.split(';')]; name=parts[0].lower()
        if not _TOKEN.fullmatch(name) or name in result or len(parts)>2: raise ValueError('Invalid encoding list')
        quality='1'
        if len(parts)==2:
            k,sep,quality=parts[1].partition('=')
            if not sep or k.lower()!='q' or not _Q.fullmatch(quality): raise ValueError('Invalid quality')
        result[name]=Decimal(quality)
    return result


def encoding_quality(header,name):
    values=encoding_parse(header); name=name.lower()
    if name in values: return values[name]
    if name=='identity': return Decimal(0) if values.get('*')==0 else Decimal(1)
    return values.get('*',Decimal(0))


def encoding_allowed(header,name):
    return encoding_quality(header,name)>0


def encoding_rank(header,available):
    return sorted((n for n in available if encoding_allowed(header,n)),key=lambda n:encoding_quality(header,n),reverse=True)


def encoding_select(header,available):
    ranked=encoding_rank(header,available)
    return ranked[0] if ranked else None


def encoding_identity_allowed(header):
    return encoding_allowed(header,'identity')


def encoding_explicit(header):
    return [n for n in encoding_parse(header) if n!='*']


def encoding_rejected(header,available):
    return [n for n in available if not encoding_allowed(header,n)]


def encoding_require(header,available):
    value=encoding_select(header,available)
    if value is None: raise ValueError('No acceptable encoding')
    return value


def encoding_vary(value=''):
    parts=[x.strip() for x in value.split(',') if x.strip()]
    if '*' in parts: return '*'
    if not any(x.lower()=='accept-encoding' for x in parts): parts.append('Accept-Encoding')
    return ', '.join(parts)
