def audit_operation_ids(app):
    seen={}
    duplicates={}
    for path,operations in app.openapi()["paths"].items():
        for method,operation in operations.items():
            if method not in ("get","post","put","patch","delete","head","options","trace"):continue
            identity=operation.get("operationId")
            if not isinstance(identity,str) or not identity:raise ValueError("Missing operation ID")
            location=(method.upper(),path)
            if identity in seen:duplicates.setdefault(identity,[seen[identity]]).append(location)
            else:seen[identity]=location
    return duplicates
def require_unique_operations(app):
    if audit_operation_ids(app):raise ValueError("Duplicate OpenAPI operation IDs")
