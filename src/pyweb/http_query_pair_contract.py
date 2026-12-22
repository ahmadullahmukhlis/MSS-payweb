from urllib.parse import parse_qsl, urlencode

def _pairs(query):
    return parse_qsl(query,keep_blank_values=True,encoding='utf-8',errors='strict',max_num_fields=1024)

def query_pairs(query):
    return _pairs(query)


def query_values(query,key):
    return [v for k,v in _pairs(query) if k==key]


def query_single(query,key,default=None):
    values=query_values(query,key)
    if len(values)>1: raise ValueError('Duplicate query parameter')
    return values[0] if values else default


def query_duplicates(query):
    from collections import Counter
    return sorted(k for k,n in Counter(k for k,v in _pairs(query)).items() if n>1)


def query_require_unique(query):
    if query_duplicates(query): raise ValueError('Duplicate query parameters')
    return dict(_pairs(query))


def query_select(query,keys):
    keys=set(keys)
    return urlencode([(k,v) for k,v in _pairs(query) if k in keys])


def query_remove(query,keys):
    keys=set(keys)
    return urlencode([(k,v) for k,v in _pairs(query) if k not in keys])


def query_append(query,key,value):
    return urlencode(_pairs(query)+[(key,value)])


def query_replace(query,key,value):
    return query_append(query_remove(query,[key]),key,value)


def query_canonical(query):
    return urlencode(sorted(_pairs(query)))
