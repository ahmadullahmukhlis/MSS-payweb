from collections.abc import Mapping

def parse_fields(value, allowed, *, maximum=100, default=''):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1:
        raise ValueError("Invalid fieldset")
    if not isinstance(default,str):raise ValueError("Invalid default fieldset")
    if not value.strip():value=default
    if len(value)>16384:raise ValueError("Fieldset exceeds budget")
    if not value.strip():return ()
    fields=tuple(x.strip() for x in value.split(",",maximum))
    if len(fields)>maximum or len(set(fields))!=len(fields) or any(not f or f not in allowed for f in fields):
        raise ValueError("Invalid requested fields")
    return fields

def sparse_resource(resource,fields,*,strict=False):
    if type(strict) is not bool:raise ValueError('Invalid projection policy')
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError('Expected fields')
    fields=tuple(islice(fields,1001))
    if len(fields)>1000:raise ValueError('Too many fields')
    if not isinstance(resource,Mapping): raise TypeError("Expected resource mapping")
    if strict and any(field not in resource for field in fields):raise ValueError('Missing resource field')
    return {field:resource[field] for field in fields if field in resource}

def fieldset_header(fields, allowed):
    from itertools import islice
    if isinstance(fields, (str, bytes)):
        raise ValueError("Expected field inventory")
    fields = tuple(islice(fields, 101))
    if len(fields) > 100 or any(not isinstance(f, str) or not f or f != f.strip() or "," in f for f in fields):
        raise ValueError("Invalid field inventory")
    value = ",".join(fields)
    parse_fields(value, allowed)
    return value

def fieldset_union(left, right, allowed):
    a, b = parse_fields(left, allowed), parse_fields(right, allowed)
    return fieldset_header(dict.fromkeys((*a, *b)), allowed)

def fieldset_intersection(left, right, allowed):
    a, b = parse_fields(left, allowed), set(parse_fields(right, allowed))
    return fieldset_header((k for k in a if k in b), allowed)

def fieldset_difference(left, right, allowed):
    a, b = parse_fields(left, allowed), set(parse_fields(right, allowed))
    return fieldset_header((k for k in a if k not in b), allowed)

def fieldset_require(value, allowed, required):
    fields = parse_fields(value, allowed)
    required = parse_fields(fieldset_header(required, allowed), allowed)
    if not set(required) <= set(fields):
        raise ValueError("Required fields omitted")
    return fields

def fieldset_defaults(value, allowed, defaults):
    return parse_fields(value, allowed, default=fieldset_header(defaults, allowed))

def sparse_collection(resources, fields, *, strict=False, maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1 <= maximum <= 10000 or isinstance(fields, (str, bytes)):
        raise ValueError("Invalid collection policy")
    fields = tuple(islice(fields, 1001))
    if len(fields) > 1000:
        raise ValueError("Too many fields")
    rows = tuple(islice(resources, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("Too many resources")
    return [sparse_resource(row, fields, strict=strict) for row in rows]

def sparse_missing(resource, fields):
    from itertools import islice
    if not isinstance(resource, Mapping) or isinstance(fields, (str, bytes)):
        raise TypeError("Expected mapping and fields")
    fields = tuple(islice(fields, 1001))
    if len(fields) > 1000:
        raise ValueError("Too many fields")
    return tuple(k for k in dict.fromkeys(fields) if k not in resource)

def sparse_with_identity(resource, value, allowed, *, identity="id"):
    fields = parse_fields(value, allowed)
    if identity not in allowed:
        raise ValueError("Identity not allowed")
    return sparse_resource(resource, tuple(dict.fromkeys((identity, *fields))), strict=True)

def sparse_document(document, value, allowed, *, key="data", maximum=1000):
    if not isinstance(document, Mapping) or key not in document:
        raise ValueError("Missing resource data")
    fields = parse_fields(value, allowed)
    data = document[key]
    projected = sparse_resource(data, fields, strict=True) if isinstance(data, Mapping) else sparse_collection(data, fields, strict=True, maximum=maximum)
    return {**document, key: projected}


def fieldset_with_required(value, allowed, required):
    fields = parse_fields(value, allowed)
    mandatory = parse_fields(fieldset_header(required, allowed), allowed)
    return tuple(dict.fromkeys((*mandatory, *fields)))


def fieldset_reject(value, allowed, forbidden):
    fields = parse_fields(value, allowed)
    if set(fields).intersection(forbidden):
        raise ValueError("Forbidden field requested")
    return fields


def fieldset_partition(value, allowed, public):
    fields = parse_fields(value, allowed)
    public = set(public)
    return {"public": tuple(k for k in fields if k in public),
            "restricted": tuple(k for k in fields if k not in public)}


def fieldset_aliases(value, aliases, allowed):
    if not isinstance(aliases, Mapping) or not aliases or any(not isinstance(k,str) or not isinstance(v,str) or v not in allowed for k,v in aliases.items()):
        raise ValueError("Invalid field aliases")
    fields = parse_fields(value, aliases)
    result = tuple(aliases[k] for k in fields)
    if len(set(result)) != len(result):
        raise ValueError("Alias collision")
    return result


def sparse_renamed_resource(resource, names, *, strict=True):
    if not isinstance(names, Mapping) or len(names) > 100 or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in names.items()) or len(set(names.values())) != len(names):
        raise ValueError("Invalid projection mapping")
    selected = sparse_resource(resource, names.keys(), strict=strict)
    return {names[k]: v for k,v in selected.items()}


def sparse_detached_resource(resource, fields, *, strict=True):
    from copy import deepcopy
    return deepcopy(sparse_resource(resource, fields, strict=strict))


def sparse_nested_resource(resource, schema, *, maximum_depth=5):
    """Project nested mappings using an explicit field tree; True admits one value."""
    if type(maximum_depth) is not int or not 1 <= maximum_depth <= 10:
        raise ValueError("Invalid projection depth")
    from copy import deepcopy
    def project(row, fields, depth):
        if depth > maximum_depth or not isinstance(row, Mapping) or not isinstance(fields, Mapping) or len(fields) > 100:
            raise ValueError("Invalid nested projection")
        result = {}
        for key, policy in fields.items():
            if not isinstance(key,str) or key not in row:
                raise ValueError("Missing requested field")
            if policy is True:
                result[key] = deepcopy(row[key])
            elif isinstance(policy, Mapping):
                result[key] = project(row[key], policy, depth+1)
            else:
                raise ValueError("Invalid field policy")
        return result
    return project(resource, schema, 1)


def sparse_nested_collection(resources, schema, *, maximum=1000, maximum_depth=5):
    from itertools import islice
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid row budget")
    rows = tuple(islice(resources, maximum+1))
    if len(rows) > maximum:
        raise ValueError("Too many resources")
    return [sparse_nested_resource(row,schema,maximum_depth=maximum_depth) for row in rows]


def sparse_field_report(resource, value, allowed):
    if not isinstance(resource, Mapping):
        raise TypeError("Expected resource mapping")
    fields = parse_fields(value, allowed)
    return {"selected": fields, "present": tuple(k for k in fields if k in resource),
            "missing": tuple(k for k in fields if k not in resource)}


def sparse_document_authorized(document, value, allowed, authorize, *, key="data", maximum=1000):
    from .orm_tools import sync_call
    if not callable(authorize):
        raise TypeError("Expected field authorization callback")
    fields = parse_fields(value, allowed)
    if any(sync_call(authorize, field) is not True for field in fields):
        raise PermissionError("Field access denied")
    return sparse_document(document, fieldset_header(fields, allowed), allowed, key=key, maximum=maximum)
