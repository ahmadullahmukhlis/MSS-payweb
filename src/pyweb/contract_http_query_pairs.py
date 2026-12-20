from urllib.parse import parse_qsl,urlencode
def query_pairs(query):
    if not isinstance(query,str) or len(query)>8192:
        raise ValueError("Invalid query")
    return tuple(parse_qsl(query,keep_blank_values=True,max_num_fields=256,errors="strict"))
def query_values(query,name):
    return tuple(v for k,v in query_pairs(query) if k==name)
def query_without(query,name):
    return urlencode([(k,v) for k,v in query_pairs(query) if k!=name])
def query_replace(query,name,value):
    if not isinstance(name,str) or not isinstance(value,str):
        raise ValueError("Expected text")
    return urlencode([(k,v) for k,v in query_pairs(query) if k!=name]+[(name,value)])
def query_duplicates(query):
    seen=set()
    duplicates=set()
    for k,_ in query_pairs(query):
        if k in seen:
            duplicates.add(k)
        seen.add(k)
    return tuple(sorted(duplicates))
