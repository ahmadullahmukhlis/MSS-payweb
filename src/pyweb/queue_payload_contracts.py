from pydantic import BaseModel
from typing import Callable

class JobContract:
    def __init__(self,queue,name,schema,handler,*,with_context=False):
        if not isinstance(schema,type) or not issubclass(schema,BaseModel):
            raise TypeError("Expected Pydantic model")
        if not callable(handler) or not name:
            raise ValueError("Invalid job contract")
        self.queue,self.name,self.schema=queue,name,schema
        def invoke(payload,*args):
            model=schema.model_validate(payload)
            return handler(model,*args)
        queue.register(name,invoke,with_context=with_context)
    def dispatch(self,payload,*,delay=0,session=None):
        model=self.schema.model_validate(payload)
        return self.queue.dispatch(self.name,model.model_dump(mode="json"),delay=delay,session=session)
