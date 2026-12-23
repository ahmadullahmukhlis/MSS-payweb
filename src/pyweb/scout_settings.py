"""Configure only fields allowed by the trusted Scout index definition."""
from .scout import MeiliEngine,_key

def configure_index(engine,actor,authorize,*,searchable,filterable=(),sortable=()):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Search engine and settings policy required")
    settings={}
    for key,values in (("searchableAttributes",searchable),("filterableAttributes",filterable),("sortableAttributes",sortable)):
        if not isinstance(values,(list,tuple)) or len(values)>64:
            raise ValueError("Invalid index field list")
        fields=[_key(v) for v in values]
        if len(set(fields))!=len(fields) or not set(fields)<=engine.fields:
            raise ValueError("Unexpected or duplicate index field")
        settings[key]=fields
    if not settings["searchableAttributes"]:
        raise ValueError("At least one explicit searchable field is required")
    if actor is None or authorize(actor,engine.index,settings) is not True:
        raise PermissionError("Index settings denied")
    return engine._task(engine._call("PATCH",f"/indexes/{engine.index}/settings",json=settings))

def setting_fields(fields,values):
    if not isinstance(values,(tuple,list)) or len(values)>64:raise ValueError('Invalid field list')
    rows=tuple(_key(v) for v in values)
    if len(set(rows))!=len(rows) or not set(rows)<=set(fields):raise ValueError('Unexpected or duplicate field')
    return rows

def settings_document(fields,*,searchable,filterable=(),sortable=()):
    result={k:list(setting_fields(fields,v)) for k,v in [('searchableAttributes',searchable),('filterableAttributes',filterable),('sortableAttributes',sortable)]}
    if not result['searchableAttributes']:raise ValueError('Searchable fields required')
    return result

def settings_parse(fields,document):
    if not isinstance(document,dict) or set(document)!={'searchableAttributes','filterableAttributes','sortableAttributes'}:raise ValueError('Invalid settings document')
    return settings_document(fields,searchable=document['searchableAttributes'],filterable=document['filterableAttributes'],sortable=document['sortableAttributes'])

def settings_diff(fields,before,after):
    a,b=settings_parse(fields,before),settings_parse(fields,after)
    return {k:{'added':tuple(v for v in b[k] if v not in a[k]),'removed':tuple(v for v in a[k] if v not in b[k]),'changed':a[k]!=b[k]} for k in a}

def settings_digest(fields,document):
    import hashlib,json
    return hashlib.sha256(json.dumps(settings_parse(fields,document),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def settings_verify(fields,document,expected):
    import hmac
    return isinstance(expected,str) and hmac.compare_digest(settings_digest(fields,document),expected)

def settings_search_order(fields,document,order):
    d=settings_parse(fields,document)
    rows=setting_fields(fields,order)
    if set(rows)!=set(d['searchableAttributes']):raise ValueError('Search order must preserve fields')
    d['searchableAttributes']=list(rows)
    return d

def settings_missing(fields,document):
    d=settings_parse(fields,document)
    return tuple(sorted(set(fields)-set().union(*map(set,d.values()))))

def settings_plan(fields,before,after):
    a,b=settings_parse(fields,before),settings_parse(fields,after)
    return {'changes':settings_diff(fields,a,b),'expected':settings_digest(fields,a),'target':settings_digest(fields,b)}

def configure_confirmed(engine,actor,authorize,*,document,expected):
    if not isinstance(engine,MeiliEngine):raise TypeError('Expected engine')
    d=settings_parse(engine.fields,document)
    if not settings_verify(engine.fields,d,expected):raise ValueError('Settings digest mismatch')
    return configure_index(engine,actor,authorize,searchable=d['searchableAttributes'],filterable=d['filterableAttributes'],sortable=d['sortableAttributes'])
