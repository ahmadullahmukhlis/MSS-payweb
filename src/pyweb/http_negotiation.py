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
