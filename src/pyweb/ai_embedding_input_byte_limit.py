class BoundedEmbeddingProvider:
    def __init__(self,provider,*,max_bytes=16384):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid input budget")
        self.provider,self.max_bytes=provider,max_bytes
    def embed(self,text):
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>self.max_bytes:raise ValueError("Invalid embedding input")
        return self.provider.embed(text)
    def complete(self,messages):return self.provider.complete(messages)
