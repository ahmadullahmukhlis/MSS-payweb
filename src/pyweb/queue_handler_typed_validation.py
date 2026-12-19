from pydantic import BaseModel

def validated_handler(schema,handler,*,strict=None,with_context=False):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(handler) or (strict is not None and type(strict) is not bool) or type(with_context) is not bool:
        raise TypeError("Invalid handler configuration")
    if with_context:
        def run(payload,context):
            return handler(schema.model_validate(payload,strict=strict),context)
    else:
        def run(payload):
            return handler(schema.model_validate(payload,strict=strict))
    return run
