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
    result={}
    for key,value in headers.items():
        if not isinstance(key,str) or not isinstance(value,str):raise TypeError("Invalid header")
        name=key.lower()
        if name in result or any(c in value for c in "\r\n"):raise ValueError("Invalid header")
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
    if (100<=status<200 or status==204 or method=="CONNECT" and 200<=status<300) and length is not None:
        raise ValueError("Content-Length forbidden")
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
    if method=="HEAD" or status==304:
        result=body_strip_headers(headers,"transfer-encoding")
        body_validate_framing(method,status,body,result)
        return result
    result=body_strip_headers(headers,"content-length","transfer-encoding")
    if allows_response_body(method,status) or status==205:result["Content-Length"]=str(len(body))
    return result


def body_sanitize(method,status,body,headers):
    if not isinstance(body,bytes):raise TypeError("Expected bytes")
    payload=body if allows_response_body(method,status) else b""
    return payload,body_normalized_headers(method,status,payload,headers)


def body_contract_report(method,status,body,headers):
    body_validate_framing(method,status,body,headers)
    return {"allowed":allows_response_body(method,status),"actual_bytes":len(body),"declared_bytes":body_content_length(headers)}


def body_checked_response(method,status,body,headers=None):
    from starlette.responses import Response
    headers=headers or {}
    body_validate(method,status,body)
    response=Response(body,status_code=status,headers=body_normalized_headers(method,status,body,headers))
    if 100<=status<200 or status==204 or method=="CONNECT" and 200<=status<300:
        if "content-length" in response.headers:del response.headers["content-length"]
    return response
