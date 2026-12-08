import json
from threading import Lock

class BudgetExceeded(RuntimeError):pass

class BudgetedProvider:
    def __init__(self,provider,*,max_calls=5,max_input_bytes=65536,max_output_bytes=32768):
        limits=(max_calls,max_input_bytes,max_output_bytes)
        if any(type(n) is not int or n<1 for n in limits):raise ValueError("Invalid budget")
        self.provider=provider
        self.max_calls,self.max_input_bytes,self.max_output_bytes=limits
        self.calls=self.input_bytes=self.output_bytes=0
        self.lock=Lock()
    def complete(self,messages):
        size=len(json.dumps(messages,ensure_ascii=False,allow_nan=False).encode())
        with self.lock:
            if self.calls>=self.max_calls or self.input_bytes+size>self.max_input_bytes or self.output_bytes>=self.max_output_bytes:raise BudgetExceeded("Provider budget exceeded")
            self.calls+=1
            self.input_bytes+=size
            result=self.provider.complete(messages)
            if not isinstance(result,str):raise TypeError("Provider must return text")
            self.output_bytes+=len(result.encode())
            if self.output_bytes>self.max_output_bytes:raise BudgetExceeded("Output budget exceeded")
            return result
