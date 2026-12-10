import math
class ThresholdIndex:
    def __init__(self,index,*,threshold=0.5):
        if type(threshold) not in (int,float) or not math.isfinite(threshold) or not -1<=threshold<=1:raise ValueError("Invalid cosine threshold")
        self.index,self.threshold=index,threshold
    def put(self,*args,**kwargs):return self.index.put(*args,**kwargs)
    def search(self,vector,limit=5):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
        hits=self.index.search(vector,limit)
        return [h for h in hits if math.isfinite(h["score"]) and h["score"]>=self.threshold]
