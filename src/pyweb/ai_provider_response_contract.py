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

def validate_dimensions(dimensions):
    if type(dimensions) is not int or not 1<=dimensions<=16384:raise ValueError("Invalid dimensions")
    return dimensions

def validate_vector(vector,dimensions):
    validate_dimensions(dimensions)
    if not isinstance(vector,list) or len(vector)!=dimensions or any(type(v) not in (int,float) or not math.isfinite(v) for v in vector):raise ValueError("Invalid embedding")
    norm=math.hypot(*vector)
    if not math.isfinite(norm) or norm==0:raise ValueError("Invalid vector norm")
    return list(vector)

def vector_norm(vector,dimensions):
    return math.hypot(*validate_vector(vector,dimensions))

def normalized_vector(vector,dimensions):
    vector=validate_vector(vector,dimensions);norm=math.hypot(*vector)
    return [v/norm for v in vector]

def validate_completion(result,*,max_bytes=262144,allow_empty=False):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216 or type(allow_empty) is not bool:raise ValueError("Invalid completion policy")
    if not isinstance(result,str) or len(result.encode())>max_bytes or (not allow_empty and not result.strip()):raise ValueError("Invalid completion")
    return result

def completion_report(result,**limits):
    text=validate_completion(result,**limits)
    return {"bytes":len(text.encode()),"characters":len(text),"empty":not text.strip()}

def embedding_report(vector,dimensions):
    return {"dimensions":dimensions,"norm":vector_norm(vector,dimensions)}

class StrictResponseProvider(CheckedProvider):
    def __init__(self,provider,*,dimensions,max_output_bytes=262144,normalize=False):
        validate_dimensions(dimensions);validate_completion("",max_bytes=max_output_bytes,allow_empty=True)
        if type(normalize) is not bool:raise ValueError("Invalid normalization")
        super().__init__(provider,dimensions=dimensions,max_output_bytes=max_output_bytes)
        self.normalize=normalize
    def embed(self,text):
        row=validate_vector(self.provider.embed(text),self.dimensions)
        return normalized_vector(row,self.dimensions) if self.normalize else row
    def complete(self,messages):
        return validate_completion(self.provider.complete(messages),max_bytes=self.max_output_bytes)

def validate_vector_batch(vectors,dimensions,*,max_items=100):
    from itertools import islice
    validate_dimensions(dimensions)
    if type(max_items) is not int or not 1<=max_items<=1000:raise ValueError("Invalid batch limit")
    rows=tuple(islice(vectors,max_items+1))
    if len(rows)>max_items:raise ValueError("Too many vectors")
    return tuple(validate_vector(row,dimensions) for row in rows)

def vector_batch_report(vectors,dimensions,**limits):
    rows=validate_vector_batch(vectors,dimensions,**limits);norms=[math.hypot(*row) for row in rows]
    return {"count":len(rows),"dimensions":dimensions,"min_norm":min(norms,default=None),"max_norm":max(norms,default=None)}
