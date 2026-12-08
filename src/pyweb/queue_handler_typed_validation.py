from pydantic import BaseModel

def validated_handler(schema,handler):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(handler):raise TypeError("Invalid handler configuration")
    def run(payload):
        return handler(schema.model_validate(payload))
    return run
