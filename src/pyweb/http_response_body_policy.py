def allows_response_body(method: str, status: int) -> bool:
    if not isinstance(method,str) or method not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS","CONNECT","TRACE"):
        raise ValueError("Invalid HTTP method")
    if type(status) is not int or not 100<=status<=599:
        raise ValueError("Invalid HTTP status")
    if method=="HEAD" or 100<=status<200 or status in (204,205,304):
        return False
    if method=="CONNECT" and 200<=status<300:
        return False
    return True

def body_status_category(status):
    if type(status) is not int or not 100<=status<=599:raise ValueError("Invalid status")
    return status//100


def body_validate(method,status,body):
    if not isinstance(body,bytes):raise TypeError("Expected bytes")
    if not allows_response_body(method,status) and body:raise ValueError("Response forbids body")
    return body


def body_header_inventory(headers):
    import re
    from collections.abc import Mapping
    if not isinstance(headers, Mapping) or len(headers)>128:
        raise ValueError("Invalid header inventory")
    result={}
    total=0
    for key,value in headers.items():
        if not isinstance(key,str) or not isinstance(value,str):raise TypeError("Invalid header")
        name=key.lower()
        if (name in result or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+",key)
                or any(ord(c)<32 and c!="\t" or ord(c)==127 or ord(c)>255 for c in value)):
            raise ValueError("Invalid header")
        total+=len(name)+len(value)
        if total>65536:
            raise ValueError("Header budget exceeded")
        result[name]=value
    return result


def body_content_length(headers):
    value=body_header_inventory(headers).get("content-length")
    if value is None:return None
    if not value.isascii() or not value.isdigit() or len(value)>20:raise ValueError("Invalid Content-Length")
    return int(value)


def body_validate_framing(method,status,body,headers):
    body_validate(method,status,body)
    inventory=body_header_inventory(headers)
    length=body_content_length(headers)
    if length is not None and "transfer-encoding" in inventory:raise ValueError("Conflicting framing")
    if 100<=status<200 or status==204 or method=="CONNECT" and 200<=status<300:
        if length is not None:raise ValueError("Content-Length forbidden")
        if "transfer-encoding" in inventory:raise ValueError("Transfer-Encoding forbidden")
    if status==205 and length not in (None,0):raise ValueError("Invalid reset length")
    if allows_response_body(method,status) and length is not None and length!=len(body):
        raise ValueError("Content-Length mismatch")
    return body


def body_strip_headers(headers,*names):
    excluded={name.lower() for name in names}
    return {key:value for key,value in headers.items() if key.lower() not in excluded}


def body_normalized_headers(method,status,body,headers):
    body_validate(method,status,body)
    body_header_inventory(headers)
    result=body_strip_headers(headers,"transfer-encoding")
    if 100<=status<200 or status==204 or method=="CONNECT" and 200<=status<300:
        result=body_strip_headers(result,"content-length")
    elif status==205:
        result=body_strip_headers(result,"content-length")
        result["Content-Length"]="0"
    elif method=="HEAD" or status==304:
        body_content_length(result)
    else:
        result=body_strip_headers(result,"content-length")
        result["Content-Length"]=str(len(body))
    body_validate_framing(method,status,body,result)
    return result


def body_sanitize(method,status,body,headers):
    if not isinstance(body,bytes):
        raise TypeError("Expected bytes")
    inventory=body_header_inventory(headers)
    payload=body if allows_response_body(method,status) else b""
    normalized=body_normalized_headers(method,status,payload,headers)
    if (method=="HEAD" and status>=200 and status not in (204,205,304)
            and "content-length" not in inventory):
        normalized["Content-Length"]=str(len(body))
    return payload,normalized

def body_contract_report(method,status,body,headers):
    body_validate_framing(method,status,body,headers)
    return {"allowed":allows_response_body(method,status),"actual_bytes":len(body),"declared_bytes":body_content_length(headers)}


def body_checked_response(method,status,body,headers=None):
    from starlette.responses import Response
    headers=headers or {}
    body_validate(method,status,body)
    response=Response(body,status_code=status,headers=body_normalized_headers(method,status,body,headers))
    if (100<=status<200 or status==204 or method=="CONNECT" and 200<=status<300
            or method=="HEAD" and status!=205 and body_content_length(headers) is None):
        if "content-length" in response.headers:del response.headers["content-length"]
    return response

def body_sanitized_response(method,status,body,headers=None):
    """Normalize buffered representations before constructing a response."""
    from starlette.responses import Response
    payload,normalized=body_sanitize(method,status,body,{} if headers is None else headers)
    response=Response(payload,status_code=status,headers=normalized)
    if (100<=status<200 or status==204 or method=="CONNECT" and 200<=status<300
            or status==304 and body_content_length(normalized) is None):
        if "content-length" in response.headers:del response.headers["content-length"]
    return response

def body_json_response(method,status,value,*,headers=None,maximum=1048576):
    from .storage_atomic_json_document import document_bytes
    raw=document_bytes(value,maximum=maximum)
    supplied={} if headers is None else headers
    body_header_inventory(supplied)
    normalized=body_strip_headers(supplied,"content-type")
    normalized["Content-Type"]="application/json"
    return body_sanitized_response(method,status,raw,normalized)

def body_empty_response(method,status,*,headers=None):
    return body_sanitized_response(method,status,b"",headers)

def body_response_report(method,response):
    return body_contract_report(method,response.status_code,response.body,dict(response.headers))
