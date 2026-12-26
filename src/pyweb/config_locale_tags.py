"""Conservative language and region tags for application configuration."""
import re
_PATTERN=re.compile(r"([A-Za-z]{2,3})(?:-([A-Za-z]{4}))?(?:-([A-Za-z]{2}|[0-9]{3}))?",re.ASCII)
def locale_parts(value):
    if not isinstance(value,str) or not (m:=_PATTERN.fullmatch(value)):
        raise ValueError("Invalid locale tag")
    return m[1].lower(),m[2].title() if m[2] else None,m[3].upper() if m[3] else None
def locale_tag(value): return "-".join(p for p in locale_parts(value) if p is not None)
def locale_language(value): return locale_parts(value)[0]
def locale_script(value): return locale_parts(value)[1]
def locale_region(value): return locale_parts(value)[2]
def locale_fallbacks(value):
    language,script,region=locale_parts(value)
    return tuple(dict.fromkeys([locale_tag(value),"-".join(p for p in (language,script) if p),language]))
def locale_select(requested,available):
    from itertools import islice
    rows=tuple(islice(available,1001))
    if len(rows)>1000: raise ValueError("Locale limit exceeded")
    known=set(map(locale_tag,rows))
    return next((v for v in locale_fallbacks(requested) if v in known),None)
def locale_same_language(left,right): return locale_language(left)==locale_language(right)
def locale_with_region(value,region):
    language,script,_=locale_parts(value)
    if not isinstance(region,str) or not re.fullmatch(r"[A-Za-z]{2}|[0-9]{3}",region): raise ValueError("Invalid region")
    return locale_tag("-".join(p for p in (language,script,region) if p))
def locale_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:locale_tag(v) for k,v in values.items()}
