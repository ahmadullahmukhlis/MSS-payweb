def _catalogs(catalogs):
    if not isinstance(catalogs,(list,tuple)) or len(catalogs)>100 or any(not isinstance(c,dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in c.items()) for c in catalogs):
        raise ValueError("Invalid catalogs")
    return catalogs
def overlay_catalogs(catalogs):
    result={}
    for catalog in reversed(_catalogs(catalogs)):
        result.update(catalog)
    return result
def translation_source(catalogs,key):
    return next((i for i,c in enumerate(_catalogs(catalogs)) if key in c),None)
def fallback_only_keys(catalogs):
    catalogs=_catalogs(catalogs)
    return tuple(sorted(overlay_catalogs(catalogs).keys()-catalogs[0].keys())) if catalogs else ()
def shadowed_keys(catalogs):
    seen=set()
    repeated=set()
    for catalog in _catalogs(catalogs):
        repeated.update(seen&catalog.keys())
        seen.update(catalog)
    return tuple(sorted(repeated))
def effective_key_count(catalogs):
    return len(overlay_catalogs(catalogs))
