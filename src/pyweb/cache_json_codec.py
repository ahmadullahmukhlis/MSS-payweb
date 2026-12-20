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
        import math
        def pairs(items):
            result={}
            for key,value in items:
                if key in result:raise ValueError("Duplicate cache key")
                result[key]=value
            return result
        def number(value):
            parsed=float(value)
            if not math.isfinite(parsed):raise ValueError("Nonfinite number")
            return parsed
        result=json.loads(data.decode("utf-8"),parse_constant=reject,parse_float=number,object_pairs_hook=pairs)
        json.dumps(result,ensure_ascii=False,allow_nan=False).encode("utf-8")
        return result
