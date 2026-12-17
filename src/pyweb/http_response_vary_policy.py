def vary(response,*fields):
    existing=[v.strip() for v in response.headers.get("vary","").split(",") if v.strip()]
    for field in fields:
        if not isinstance(field,str) or not field or not field.isascii() or any(not(c.isalnum() or c=="-") for c in field):raise ValueError("Invalid header field")
    if "*" in existing:return response
    seen={v.lower() for v in existing}
    for field in fields:
        if field.lower() not in seen:
            existing.append(field)
            seen.add(field.lower())
    if existing:response.headers["Vary"]=", ".join(existing)
    return response

def validate_field(field):
    import re
    if not isinstance(field,str) or not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+",field) or field=="*":raise ValueError("Invalid field")
    return field.lower()

def parse_vary(value):
    if not isinstance(value,str) or len(value)>8192:raise ValueError("Invalid Vary")
    if not value.strip():return ()
    fields=[v.strip() for v in value.split(",")]
    if "*" in fields:return ("*",)
    return tuple(dict.fromkeys(validate_field(v) for v in fields))

def vary_fields(response):
    return parse_vary(",".join(response.headers.getlist("vary")))

def set_vary(response,*fields):
    if len(fields)>100:raise ValueError("Too many fields")
    value=parse_vary(",".join(fields))
    if value:response.headers["Vary"]=", ".join(value)
    elif "Vary" in response.headers:del response.headers["Vary"]
    return response

def merge_vary(response,*fields):
    return set_vary(response,*vary_fields(response),*fields)

def remove_vary(response,*fields):
    current=vary_fields(response)
    if current==("*",):return response
    excluded={validate_field(f) for f in fields}
    return set_vary(response,*(f for f in current if f not in excluded))

def varies_on(response,field):
    field=validate_field(field);current=vary_fields(response)
    return current==("*",) or field in current

def vary_all(response):
    return set_vary(response,"*")

def vary_dimensions(response,request_headers):
    fields=vary_fields(response)
    if fields==("*",):raise ValueError("Wildcard cannot form a reusable cache variant")
    return tuple((field,tuple(request_headers.getlist(field))) for field in sorted(fields))

def variant_matches(response,left,right):
    if vary_fields(response)==("*",):return False
    return vary_dimensions(response,left)==vary_dimensions(response,right)
