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

def encoding_header_checked(header):
    if header is None:return None
    if not isinstance(header,str) or len(header)>8192 or any(ord(c)<32 and c!='\t' or ord(c)==127 for c in header):raise ValueError('Invalid encoding header')
    if header.count(',')>=100:raise ValueError('Too many encodings')
    return encoding_parse(header)

def encoding_available(available):
    from itertools import islice
    if isinstance(available,(str,bytes)):raise ValueError('Expected encodings')
    rows=tuple(islice(available,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,str) or not _TOKEN.fullmatch(v) or v=='*' for v in rows) or len({v.lower() for v in rows})!=len(rows):raise ValueError('Invalid available encodings')
    return rows

def encoding_negotiated_quality(header,name):
    name=encoding_available([name])[0].lower();values=encoding_header_checked(header)
    if values is None:return Decimal(1)
    if name in values:return values[name]
    if name=='identity':return Decimal(0) if values.get('*')==0 else Decimal(1)
    return values.get('*',Decimal(0))

def encoding_preferences(header,available):
    rows=encoding_available(available)
    return tuple(sorted(((name,encoding_negotiated_quality(header,name)) for name in rows),key=lambda item:item[1],reverse=True))

def encoding_negotiate(header,available):
    return next((name for name,q in encoding_preferences(header,available) if q>0),None)

def encoding_negotiation_report(header,available):
    rows=encoding_preferences(header,available)
    return {'selected':next((name for name,q in rows if q>0),None),'acceptable':tuple(name for name,q in rows if q>0),'rejected':tuple(name for name,q in rows if not q)}

def encoding_response_headers(header,available,*,vary=''):
    if not isinstance(vary,str) or len(vary)>8192 or any(ord(c)<32 or ord(c)==127 for c in vary):raise ValueError('Invalid Vary header')
    name=encoding_negotiate(header,available)
    if name is None:raise ValueError('No acceptable encoding')
    result={'Vary':encoding_vary(vary)}
    if name.lower()!='identity':result['Content-Encoding']=name.lower()
    return result

def encoding_representation(header,representations):
    if not isinstance(representations,dict) or any(not isinstance(v,bytes) for v in representations.values()):raise ValueError('Expected binary representations')
    name=encoding_negotiate(header,representations.keys())
    if name is None:raise ValueError('No acceptable encoding')
    return {'encoding':name,'body':representations[name],'headers':encoding_response_headers(header,representations.keys())}

def encoding_admit_response(header,representations,*,media_type='application/octet-stream'):
    from starlette.responses import Response
    if not isinstance(media_type,str) or not re.fullmatch(r'[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+',media_type):raise ValueError('Invalid media type')
    rows=encoding_available(representations.keys()) if isinstance(representations,dict) else encoding_available([])
    if any(not isinstance(v,bytes) for v in representations.values()):raise ValueError('Expected binary representations')
    if encoding_negotiate(header,rows) is None:return Response(status_code=406,headers={'Vary':'Accept-Encoding','Cache-Control':'no-store'})
    selected=encoding_representation(header,representations)
    return Response(selected['body'],media_type=media_type,headers=selected['headers'])

def encoding_cache_key(header,available):
    name=encoding_negotiate(header,available)
    return None if name is None else name.lower()


def encoding_smallest_representation(header, representations, *, maximum_bytes=10485760, vary=""):
    """Prefer highest client quality, then smallest encoded representation."""
    if type(maximum_bytes) is not int or not 0 <= maximum_bytes <= 1073741824:
        raise ValueError("Invalid representation budget")
    if not isinstance(representations,dict):
        raise ValueError("Expected binary representations")
    names=encoding_available(representations.keys())
    if any(not isinstance(value,bytes) for value in representations.values()):
        raise ValueError("Expected binary representations")
    if not isinstance(vary,str) or len(vary)>8192 or any(ord(c)<32 or ord(c)==127 for c in vary):
        raise ValueError("Invalid Vary header")
    ranked=[(name,q) for name,q in encoding_preferences(header,names)
            if q>0 and len(representations[name])<=maximum_bytes]
    if not ranked:
        return None
    name,q=min(ranked,key=lambda row:(-row[1],len(representations[row[0]])))
    body=representations[name]
    headers={"Vary":encoding_vary(vary),"Content-Length":str(len(body))}
    if name.lower()!="identity":
        headers["Content-Encoding"]=name.lower()
    return {"encoding":name,"body":body,"headers":headers,"quality":q}
