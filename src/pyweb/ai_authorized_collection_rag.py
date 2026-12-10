from .ai import RAG
from .agents import PersistentVectorIndex
class ScopedRAG:
    def __init__(self,db,provider,dimensions,authorize):
        if not callable(authorize):raise TypeError("Policy required")
        self.db,self.provider,self.dimensions,self.authorize=db,provider,dimensions,authorize
    def collection(self,actor,name,action):
        if self.authorize(actor,name,action) is not True:raise PermissionError("Collection unavailable")
        return RAG(self.provider,PersistentVectorIndex(self.db,name,self.dimensions))
    def add(self,actor,name,key,text):return self.collection(actor,name,"write").add(key,text)
    def answer(self,actor,name,question,limit=3):
        if type(limit) is not int or not 1<=limit<=20:raise ValueError("Invalid limit")
        return self.collection(actor,name,"read").answer(question,limit)
