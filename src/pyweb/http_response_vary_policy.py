import re
_FIELD=re.compile(r"[!#$%&'+.^_`|~0-9A-Za-z-]+")
def vary(response,*fields):
    if len(fields)>128 or any(not isinstance(f,str) or not 1<=len(f)<=128 or not _FIELD.fullmatch(f) for f in fields):raise ValueError("Invalid header field")
    lines=response.headers.getlist("vary")
    if sum(len(v) for v in lines)>8192:raise ValueError("Vary header too large")
    existing=[v.strip() for line in lines for v in line.split(",") if v.strip()]
    if "*" in existing:
        response.headers["Vary"]="*"
        return response
    if any(not _FIELD.fullmatch(f) for f in existing):raise ValueError("Invalid existing Vary field")
    seen=set();result=[]
    for field in (*existing,*fields):
        if field.lower() not in seen:
            result.append(field);seen.add(field.lower())
    if len(result)>128:raise ValueError("Too many Vary fields")
    if result:response.headers["Vary"]=", ".join(result)
    return response
