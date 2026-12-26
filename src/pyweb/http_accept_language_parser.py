import re

def language_preferences(header: str):
    if not isinstance(header,str) or len(header)>8192:
        raise ValueError("Invalid language header")
    items=[]
    for index, item in enumerate(header.split(",")):
        item=item.strip()
        if not item: continue
        match=re.fullmatch(r"([A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*|\*)(?:\s*;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?",item)
        if not match: raise ValueError("Invalid language preference")
        tag,quality=match.groups()
        q=float(quality) if quality is not None else 1.0
        items.append((tag.lower(),q,index))
    return tuple((tag,q) for tag,q,index in sorted(items,key=lambda row:(-row[1],row[2])) if q>0)

def language_range_inventory(header):
    if not isinstance(header,str) or len(header)>8192 or any(ord(c)<32 and c!='\t' or ord(c)==127 for c in header): raise ValueError('Invalid language header')
    result={}
    for part in header.split(','):
        if not part.strip(): continue
        match=re.fullmatch(r'([A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*|\*)(?:\s*;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?',part.strip())
        if match is None: raise ValueError('Invalid language range')
        tag,q=match.groups();tag=tag.lower()
        if tag in result or len(result)>=100: raise ValueError('Duplicate or excessive language ranges')
        result[tag]=1000 if q is None else int((q.split('.')[0] or '0'))*1000+int((q.partition('.')[2]+'000')[:3])
    return result

def supported_languages(languages):
    from itertools import islice
    if isinstance(languages,(str,bytes)): raise ValueError('Expected languages')
    rows=tuple(islice(languages,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*',v) for v in rows) or len({v.lower() for v in rows})!=len(rows): raise ValueError('Invalid supported languages')
    return rows

def language_quality(header,language):
    supported_languages([language]);rows=language_range_inventory(header);tag=language.lower()
    if not rows: return 1000
    matches=[(len(k),v) for k,v in rows.items() if k=='*' or tag==k or tag.startswith(k+'-')]
    return max(matches)[1] if matches else 0

def rank_languages(header,languages):
    rows=supported_languages(languages);scores=[(v,language_quality(header,v)) for v in rows]
    return tuple(v for v,q in sorted(scores,key=lambda item:-item[1]) if q>0)

def select_language(header,languages,*,default=None):
    rows=supported_languages(languages)
    if default is not None and default not in rows: raise ValueError('Unsupported default')
    if not language_range_inventory(header) and default is not None: return default
    return next(iter(rank_languages(header,rows)),None)

def language_header(languages):
    return ', '.join(supported_languages(languages))

def language_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected headers')
    rows=tuple(islice(values,33))
    if len(rows)>32 or any(not isinstance(v,str) for v in rows): raise ValueError('Invalid headers')
    header=','.join(rows);language_range_inventory(header)
    return header

def language_decision(header,languages,*,default=None):
    rows=supported_languages(languages);selected=select_language(header,rows,default=default)
    return {'selected':selected,'acceptable':rank_languages(header,rows),'excluded':tuple(v for v in rows if language_quality(header,v)==0)}

def language_response(response,language):
    supported_languages([language])
    from .http_response_vary_policy import vary
    response.headers['Content-Language']=language
    return vary(response,'Accept-Language')

def language_dependency(languages,*,default=None):
    from fastapi import Request,HTTPException
    rows=supported_languages(languages);select_language('',rows,default=default)
    def dependency(request:Request):
        try: chosen=select_language(language_from_headers(request.headers.getlist('accept-language')),rows,default=default)
        except ValueError: raise HTTPException(400,'Invalid language preferences') from None
        if chosen is None: raise HTTPException(406,'No acceptable language')
        return chosen
    return dependency

def language_catalog_contract(catalogs,default):
    if not isinstance(catalogs,dict):raise ValueError("Invalid catalog")
    rows=supported_languages(catalogs)
    if default not in rows or any(not isinstance(v,dict) or len(v)>10000 or any(not isinstance(k,str) or not isinstance(t,str) for k,t in v.items()) for v in catalogs.values()):raise ValueError("Invalid translations")
    return {"catalogs":{k:dict(v) for k,v in catalogs.items()},"default":default}

def language_catalog_missing(contract,language):
    contract=language_catalog_contract(**contract);base=contract["catalogs"][contract["default"]]
    return tuple(sorted(base.keys()-contract["catalogs"][language].keys()))

def language_catalog_require(contract):
    contract=language_catalog_contract(**contract)
    if any(language_catalog_missing(contract,k) for k in contract["catalogs"]):raise ValueError("Translation coverage incomplete")
    return contract

def language_catalog_select(header,contract):
    contract=language_catalog_contract(**contract)
    selected=select_language(header,contract["catalogs"],default=contract["default"])
    if selected is None:raise ValueError("No acceptable language")
    return selected

def language_catalog_translate(header,contract,key):
    contract=language_catalog_contract(**contract);selected=language_catalog_select(header,contract)
    values=contract["catalogs"][selected]
    if key not in values:raise LookupError("Translation missing in selected language")
    return {"language":selected,"text":values[key]}

def language_catalog_response(header,contract,key):
    from starlette.responses import JSONResponse
    row=language_catalog_translate(header,contract,key)
    return language_response(JSONResponse({"message":row["text"]}),row["language"])

def language_catalog_coverage(contract):
    contract=language_catalog_contract(**contract);total=len(contract["catalogs"][contract["default"]])
    return {k:{"missing":language_catalog_missing(contract,k),"total":total} for k in contract["catalogs"]}

def language_catalog_changes(previous,current):
    a,b=map(lambda v:language_catalog_contract(**v),(previous,current))
    return {"added":tuple(sorted(b["catalogs"].keys()-a["catalogs"].keys())),"removed":tuple(sorted(a["catalogs"].keys()-b["catalogs"].keys())),"changed":tuple(sorted(k for k in a["catalogs"].keys()&b["catalogs"].keys() if a["catalogs"][k]!=b["catalogs"][k]))}

def language_catalog_dependency(contract):
    from fastapi import Depends
    contract=language_catalog_contract(**contract)
    negotiate=language_dependency(contract["catalogs"],default=contract["default"])
    def dependency(language=Depends(negotiate)):
        return {"language":language,"catalog":dict(contract["catalogs"][language])}
    return dependency

def language_catalog_router(contract):
    from fastapi import APIRouter,Depends
    from starlette.responses import JSONResponse
    router=APIRouter();dependency=language_catalog_dependency(contract)
    @router.get("/translations")
    def translations(row=Depends(dependency)):
        return language_response(JSONResponse(row["catalog"]),row["language"])
    return router


def language_catalog_lookup_many(header,contract,keys,*,fallback=False):
    """Resolve one language and return per-key translation provenance."""
    from itertools import islice
    if type(fallback) is not bool or isinstance(keys,(str,bytes)):
        raise ValueError("Invalid translation lookup")
    keys=tuple(islice(keys,101))
    if len(keys)>100 or any(not isinstance(key,str) or not key for key in keys):
        raise ValueError("Invalid translation keys")
    if len(set(keys))!=len(keys):
        raise ValueError("Duplicate translation keys")
    contract=language_catalog_contract(**contract)
    selected=language_catalog_select(header,contract)
    catalogs=contract["catalogs"]
    default=contract["default"]
    result={}
    for key in keys:
        source=selected if key in catalogs[selected] else default if fallback and key in catalogs[default] else None
        if source is None:
            result[key]={"text":None,"language":None,"missing":True}
        else:
            result[key]={"text":catalogs[source][key],"language":source,"missing":False}
    return {"language":selected,"translations":result}
