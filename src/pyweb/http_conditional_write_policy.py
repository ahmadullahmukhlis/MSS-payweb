from fastapi import HTTPException

def require_if_match(header,current):
    if not isinstance(current,str) or len(current)<2 or current[0]!='"' or current[-1]!='"' or any(c in current[1:-1] for c in ('"',',')):raise ValueError("Expected strong ETag")
    if header is None:raise HTTPException(428,"If-Match required")
    if not isinstance(header,str) or len(header)>8192:raise HTTPException(400,"Invalid If-Match")
    if header.strip()=="*":return
    tags=[v.strip() for v in header.split(",")]
    if current not in tags:raise HTTPException(412,"Resource version changed")
