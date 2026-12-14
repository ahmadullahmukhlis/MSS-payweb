import math
class CheckedProvider:
    def __init__(self,provider,*,dimensions,max_output_bytes=262144):
        if type(dimensions) is not int or dimensions<1 or type(max_output_bytes) is not int or max_output_bytes<1:raise ValueError("Invalid provider contract")
        self.provider,self.dimensions,self.max_output_bytes=provider,dimensions,max_output_bytes
    def complete(self,messages):
        result=self.provider.complete(messages)
        if not isinstance(result,str) or len(result.encode())>self.max_output_bytes:raise ValueError("Invalid completion")
        return result
    def embed(self,text):
        vector=self.provider.embed(text)
        if not isinstance(vector,list) or len(vector)!=self.dimensions or any(type(v) not in (int,float) or not math.isfinite(v) for v in vector):raise ValueError("Invalid embedding")
        if not math.hypot(*vector):raise ValueError("Zero embedding")
        return vector
