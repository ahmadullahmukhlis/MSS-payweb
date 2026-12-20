import json
class JsonCacheCodec:
    def __init__(self,maximum=65536):
        if type(maximum) is not int or maximum<1: raise ValueError("Invalid limit")
        self.maximum=maximum
    def encode(self,value):
        data=json.dumps(value,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
        if len(data)>self.maximum: raise ValueError("Cache value too large")
        return data
    def decode(self,data):
        if not isinstance(data,bytes) or len(data)>self.maximum: raise ValueError("Invalid cache value")
        def reject(value): raise ValueError("Nonfinite number")
        return json.loads(data,parse_constant=reject)
