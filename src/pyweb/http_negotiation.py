import re
from decimal import Decimal
def parse_preferences(header):
    result=[]
    for index,part in enumerate(header.split(",")):
        segments=[s.strip() for s in part.split(";")]
        token=segments[0].lower()
        if not token:continue
        quality=Decimal(1)
        seen_quality=False
        for param in segments[1:]:
            key,sep,value=param.partition("=")
            if key.strip().lower()=="q":
                if seen_quality:raise ValueError("Duplicate quality")
                seen_quality=True
                value=value.strip()
                if not sep or not re.fullmatch(r"(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)",value):raise ValueError("Invalid quality")
                quality=Decimal(value)
        result.append((token,quality,index))
    return result
def _quality(preferences,token,match):
    choices=[(match(pattern,token),-index,q) for pattern,q,index in preferences if match(pattern,token)>=0]
    return max(choices)[2] if choices else Decimal(0)
def media_specificity(pattern,token):
    if pattern==token:return 2
    if pattern=="*/*":return 0
    if pattern.endswith("/*") and token.startswith(pattern[:-1]):return 1
    return -1
def language_specificity(pattern,token):
    if pattern==token:return 1000
    if pattern=="*":return 0
    if token.startswith(pattern+"-"):return len(pattern)
    return -1
def token_specificity(pattern,token):
    return 1 if pattern==token else 0 if pattern=="*" else -1
def media_quality(header,media):
    return _quality(parse_preferences(header),media.lower(),media_specificity) if header else Decimal(1)
def language_quality(header,language):
    return _quality(parse_preferences(header),language.lower(),language_specificity) if header else Decimal(1)
def encoding_quality(header,encoding):
    if header is None:return Decimal(1)
    if not header.strip():return Decimal(1) if encoding.lower()=="identity" else Decimal(0)
    prefs=parse_preferences(header);encoding=encoding.lower()
    if encoding=="identity" and not any(p in ("identity","*") for p,q,i in prefs):return Decimal(1)
    return _quality(prefs,encoding,token_specificity)
def _choose(header,available,quality):
    scored=[(quality(header,v),-i,v) for i,v in enumerate(available)]
    return max(scored)[2] if scored and max(scored)[0]>0 else None
def negotiate_media(header,available):return _choose(header,available,media_quality)
def negotiate_language(header,available):return _choose(header,available,language_quality)
def negotiate_encoding(header,available):return _choose(header,available,encoding_quality)
def accepts_media(header,media):return media_quality(header,media)>0
def accepts_language(header,language):return language_quality(header,language)>0

def _report(header,available,quality):
    if header is not None and (not isinstance(header,str) or len(header)>8192): raise ValueError('Invalid header')
    if not isinstance(available,(list,tuple)) or len(available)>100 or any(not isinstance(v,str) or not 1<=len(v)<=256 for v in available) or len(set(available))!=len(available): raise ValueError('Invalid choices')
    return {v:quality(header,v) for v in available}

def _rank(header,available,quality):
    report=_report(header,available,quality)
    return tuple(v for v in sorted(report,key=report.get,reverse=True) if report[v]>0)

def _require(ranked):
    from fastapi import HTTPException
    if not ranked: raise HTTPException(406,'No acceptable representation')
    return ranked[0]

def rank_media(header,available):
    return _rank(header,available,media_quality)

def rank_languages(header,available):
    return _rank(header,available,language_quality)

def rank_encodings(header,available):
    return _rank(header,available,encoding_quality)

def media_report(header,available):
    return _report(header,available,media_quality)

def language_report(header,available):
    return _report(header,available,language_quality)

def encoding_report(header,available):
    return _report(header,available,encoding_quality)

def require_media(header,available):
    return _require(rank_media(header,available))

def require_language(header,available):
    return _require(rank_languages(header,available))

def require_encoding(header,available):
    return _require(rank_encodings(header,available))

def negotiate_variant(headers,variants):
    if not isinstance(headers,dict) or not isinstance(variants,(tuple,list)) or not 1<=len(variants)<=100: raise ValueError('Invalid variant selection')
    scores=[]
    for i,v in enumerate(variants):
        if not isinstance(v,dict) or set(v)!={'media','language','encoding'}: raise ValueError('Invalid variant')
        score=media_quality(headers.get('accept'),v['media'])*language_quality(headers.get('accept-language'),v['language'])*encoding_quality(headers.get('accept-encoding'),v['encoding'])
        if score>0: scores.append((score,-i,v))
    return dict(max(scores)[2]) if scores else None
