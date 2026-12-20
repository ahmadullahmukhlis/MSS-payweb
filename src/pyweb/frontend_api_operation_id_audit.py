"""Audit OpenAPI operation identifiers without exposing operation payloads."""
METHODS=frozenset(("get","post","put","patch","delete","head","options","trace"))
def audit_operation_ids(app,*,maximum=10000):
    if type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid operation budget")
    schema=app.openapi()
    if not isinstance(schema,dict) or not isinstance(schema.get("paths"),dict):
        raise ValueError("Invalid OpenAPI paths")
    seen={}
    duplicates={}
    count=0
    for path,operations in schema["paths"].items():
        if not isinstance(path,str) or not path.startswith("/") or not isinstance(operations,dict):
            raise ValueError("Invalid OpenAPI path")
        for method,operation in operations.items():
            if method not in METHODS: continue
            count+=1
            if count>maximum: raise ValueError("Operation inventory exceeded")
            if not isinstance(operation,dict): raise ValueError("Invalid operation")
            identity=operation.get("operationId")
            if not isinstance(identity,str) or not 1<=len(identity)<=256 or not identity.strip() or not identity.isprintable():
                raise ValueError("Missing or invalid operation ID")
            location=(method.upper(),path)
            if identity in seen: duplicates.setdefault(identity,[seen[identity]]).append(location)
            else: seen[identity]=location
    return duplicates
def require_unique_operations(app,*,maximum=10000):
    if audit_operation_ids(app,maximum=maximum): raise ValueError("Duplicate OpenAPI operation IDs")
