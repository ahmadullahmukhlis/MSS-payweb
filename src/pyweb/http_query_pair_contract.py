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

def query_checked_pairs(query,*,maximum=8192):
    import re
    if not isinstance(query,str) or type(maximum) is not int or not 1<=maximum<=65536 or len(query.encode('utf-8'))>maximum or re.search(r'%(?![0-9A-Fa-f]{2})',query):raise ValueError('Invalid query')
    rows=_pairs(query)
    if any(not k or any(ord(c)<32 or ord(c)==127 for c in k+v) for k,v in rows):raise ValueError('Invalid query field')
    return tuple(rows)

def query_schema(fields):
    if not isinstance(fields,dict) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or not k or v not in ('text','integer','boolean','list') for k,v in fields.items()):raise ValueError('Invalid query schema')
    return dict(fields)

def query_parse_integer(value,*,minimum=-(2**63),maximum=2**63-1):
    import re
    if type(minimum) is not int or type(maximum) is not int or minimum>maximum or not isinstance(value,str) or not re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})',value):raise ValueError('Invalid integer parameter')
    result=int(value)
    if not minimum<=result<=maximum:raise ValueError('Integer out of bounds')
    return result

def query_parse_boolean(value):
    if value not in ('true','false','1','0'):raise ValueError('Invalid boolean parameter')
    return value in ('true','1')

def query_typed(query,fields,*,required=()):
    schema=query_schema(fields);rows=query_checked_pairs(query)
    if not isinstance(required,(tuple,list,set,frozenset)) or not set(required)<=schema.keys():raise ValueError('Invalid required fields')
    result={}
    for key,value in rows:
        if key not in schema:raise ValueError('Unknown query parameter')
        kind=schema[key]
        if kind=='list':result.setdefault(key,[]).append(value);continue
        if key in result:raise ValueError('Duplicate query parameter')
        result[key]=query_parse_integer(value) if kind=='integer' else query_parse_boolean(value) if kind=='boolean' else value
    if not set(required)<=result.keys():raise ValueError('Missing required parameter')
    return result

def query_encode_typed(values,fields):
    schema=query_schema(fields)
    if not isinstance(values,dict) or not values.keys()<=schema.keys():raise ValueError('Unknown query value')
    rows=[]
    for key,value in values.items():
        kind=schema[key]
        if kind=='list':
            if not isinstance(value,(list,tuple)) or not value or len(value)>100 or any(not isinstance(v,str) for v in value):raise ValueError('Invalid list')
            rows.extend((key,v) for v in value);continue
        if kind=='integer' and type(value) is int:value=str(query_parse_integer(str(value)))
        elif kind=='boolean' and type(value) is bool:value='true' if value else 'false'
        elif kind!='text' or not isinstance(value,str):raise ValueError('Invalid query value')
        rows.append((key,value))
    encoded=urlencode(rows);query_checked_pairs(encoded);return encoded

def query_typed_canonical(query,fields,*,required=()):
    values=query_typed(query,fields,required=required)
    return query_encode_typed(dict(sorted(values.items())),fields)

def query_typed_changes(before,after,fields):
    a,b=query_typed(before,fields),query_typed(after,fields)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def query_typed_digest(query,fields,*,required=()):
    import hashlib
    return hashlib.sha256(query_typed_canonical(query,fields,required=required).encode()).hexdigest()

def query_require_unchanged(before,after,fields,protected):
    schema=query_schema(fields)
    if not isinstance(protected,(tuple,list,set,frozenset)) or not set(protected)<=schema.keys():raise ValueError('Invalid protected fields')
    changes=query_typed_changes(before,after,schema)
    if set(protected)&set().union(*changes.values()):raise ValueError('Protected query changed')
    return changes


def query_constrained(query, fields, *, required=(), defaults=None, constraints=None):
    """Validate typed query fields, defaults, length limits and numeric bounds.

    Constraints accept minimum/maximum for integers, min_length/max_length
    for text and lists, and choices for scalar or individual list values.
    """
    schema = query_schema(fields)
    defaults = {} if defaults is None else defaults
    constraints = {} if constraints is None else constraints
    if not isinstance(defaults, dict) or not isinstance(constraints, dict):
        raise ValueError("Invalid query contract")
    if not defaults.keys() <= schema.keys() or not constraints.keys() <= schema.keys():
        raise ValueError("Unknown query contract field")
    if not isinstance(required, (tuple, list, set, frozenset)) or not set(required) <= schema.keys():
        raise ValueError("Invalid required fields")
    if set(required) & defaults.keys():
        raise ValueError("Required fields cannot have defaults")
    # Validate default types and encoding against the same wire format.
    default_values = query_typed(query_encode_typed(defaults, schema), schema)
    allowed = {"integer": {"minimum", "maximum", "choices"},
               "boolean": {"choices"}, "text": {"min_length", "max_length", "choices"},
               "list": {"min_length", "max_length", "choices"}}
    for name, rule in constraints.items():
        if not isinstance(rule, dict) or not rule.keys() <= allowed[schema[name]]:
            raise ValueError("Invalid field constraints")
        for option in ("minimum", "maximum", "min_length", "max_length"):
            if option in rule and (type(rule[option]) is not int or
                                  (option.endswith("length") and not 0 <= rule[option] <= 65536)):
                raise ValueError("Invalid query bound")
        for lo, hi in (("minimum", "maximum"), ("min_length", "max_length")):
            if lo in rule and hi in rule and rule[lo] > rule[hi]:
                raise ValueError("Inverted query bounds")
        if "choices" in rule:
            values = rule["choices"]
            expected = {"integer": int, "boolean": bool, "text": str, "list": str}[schema[name]]
            if not isinstance(values, (list, tuple)) or not 1 <= len(values) <= 100 or any(type(v) is not expected for v in values):
                raise ValueError("Invalid query choices")
    def check(name, value):
        rule = constraints.get(name, {})
        if "minimum" in rule and value < rule["minimum"] or "maximum" in rule and value > rule["maximum"]:
            raise ValueError("Query value outside bounds: " + name)
        if "min_length" in rule and len(value) < rule["min_length"] or "max_length" in rule and len(value) > rule["max_length"]:
            raise ValueError("Query length outside bounds: " + name)
        if "choices" in rule:
            items = value if schema[name] == "list" else [value]
            if any(item not in rule["choices"] for item in items):
                raise ValueError("Unexpected query choice: " + name)
    for name, value in default_values.items():
        check(name, value)
    parsed = query_typed(query, schema, required=required)
    result = {**default_values, **parsed}
    for name, value in result.items():
        check(name, value)
    return result
