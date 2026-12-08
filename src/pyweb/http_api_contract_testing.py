from pydantic import BaseModel

def assert_response(response,schema,*,status=200):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError("Expected Pydantic schema")
    assert response.status_code==status,f"Unexpected status: {response.status_code}"
    media=response.headers.get("content-type","").split(";")[0].strip().lower()
    assert media=="application/json" or media.endswith("+json"),"Expected JSON response"
    return schema.model_validate(response.json(),strict=True)

def assert_private_response(response):
    directives={part.strip().lower() for part in response.headers.get("cache-control","").split(",")}
    assert "no-store" in directives,"Sensitive response must not be stored"
    assert "public" not in directives,"Sensitive response cannot be public"
