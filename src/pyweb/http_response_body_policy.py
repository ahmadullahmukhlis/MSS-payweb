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
