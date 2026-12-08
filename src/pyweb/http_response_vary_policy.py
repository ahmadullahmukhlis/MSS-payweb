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
