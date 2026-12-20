from pydantic import BaseModel
from typing import Callable
import re

class JobContract:
    def __init__(self,queue,name,schema,handler,*,with_context=False,strict=None):
        if not isinstance(schema,type) or not issubclass(schema,BaseModel):
            raise TypeError("Expected Pydantic model")
        if not callable(handler) or not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",name) or type(with_context) is not bool or (strict is not None and type(strict) is not bool):
            raise ValueError("Invalid job contract")
        self.queue,self.name,self.schema,self.strict=queue,name,schema,strict
        def invoke(payload,*args):
            model=schema.model_validate(payload,strict=self.strict)
            return handler(model,*args)
        queue.register(name,invoke,with_context=with_context)
    def dispatch(self,payload,*,delay=0,session=None):
        if type(delay) is not int or not 0<=delay<=86400*365:raise ValueError("Invalid job delay")
        model=self.schema.model_validate(payload,strict=self.strict)
        data=model.model_dump(mode="json")
        return self.queue.dispatch(self.name,data,delay=delay,session=session)
