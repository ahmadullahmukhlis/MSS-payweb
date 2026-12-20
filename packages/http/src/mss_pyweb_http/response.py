import json
import httpx

def require_json(response,*,maximum=1048576):
    """Validate a buffered response; use ServiceHttp streaming for transport limits."""
    if not isinstance(response,httpx.Response):raise TypeError("HTTP response required")
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid response budget")
    response.raise_for_status()
    media=response.headers.get("content-type","").split(";",1)[0].strip().lower()
    if media!="application/json" and not (media.startswith("application/") and media.endswith("+json")):raise ValueError("JSON content type required")
    raw=response.content
    if len(raw)>maximum:raise ValueError("Response byte budget exceeded")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate JSON key")
            result[k]=v
        return result
    def invalid(value):raise ValueError("Nonfinite JSON number")
    def number(value):
        import math
        result=float(value)
        if not math.isfinite(result):raise ValueError("Nonfinite JSON number")
        return result
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=invalid,parse_float=number)
