import json

class JsonDocuments:
    def __init__(self,storage,*,max_bytes=1048576):
        if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid size limit")
        self.storage,self.max_bytes=storage,max_bytes
    def put(self,name,value):
        raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
        return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes)
    def get(self,name):
        with self.storage.open_read(name) as stream:raw=stream.read(self.max_bytes+1)
        if len(raw)>self.max_bytes:raise ValueError("Document exceeds limit")
        return json.loads(raw)


    def get_strict(self,name):
        from .validation_catalog import _strict_json
        with self.storage.open_read(name) as stream:raw=stream.read(self.max_bytes+1)
        if len(raw)>self.max_bytes:raise ValueError("Document exceeds limit")
        return _strict_json(raw.decode("utf-8"))

    def put_object(self,name,value):
        if not isinstance(value,dict):raise ValueError("Expected object")
        return self.put(name,value)

    def get_object(self,name):
        value=self.get_strict(name)
        if not isinstance(value,dict):raise ValueError("Expected object")
        return value

    def put_array(self,name,value):
        if not isinstance(value,list):raise ValueError("Expected array")
        return self.put(name,value)

    def get_array(self,name):
        value=self.get_strict(name)
        if not isinstance(value,list):raise ValueError("Expected array")
        return value

    def select_fields(self,name,fields):
        if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid field selection")
        value=self.get_object(name)
        return {key:value[key] for key in fields if key in value}

    def require_fields(self,name,fields):
        value=self.select_fields(name,fields)
        if len(value)!=len(fields):raise ValueError("Missing document fields")
        return value

    def copy_document(self,source,destination):
        return self.put(destination,self.get_strict(source))

    def document_digest(self,name):
        from .json_serialization import json_digest
        return json_digest(self.get_strict(name))

    def document_matches(self,name,value):
        import hmac
        from .json_serialization import json_digest
        return hmac.compare_digest(self.document_digest(name),json_digest(value))
