from fastapi import HTTPException
def field_authorized(handler,authorize):
    if not callable(handler) or not callable(authorize):raise TypeError("Callbacks required")
    def run(user,data):
        for field in sorted(data.model_fields_set):
            if authorize(user,field) is not True:raise HTTPException(403,"Field update forbidden")
        return handler(user,data)
    return run
