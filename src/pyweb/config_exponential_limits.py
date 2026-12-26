"""Integer exponential progression settings with saturation."""
from itertools import islice
class ExponentialLimits:
    def __init__(self,initial,factor,maximum):
        if any(type(v) is not int for v in (initial,factor,maximum)) or not 1<=initial<=maximum<=2**63-1 or not 1<=factor<=10**9: raise ValueError("Invalid limits")
        self.initial=initial;self.factor=factor;self.maximum=maximum
    def value(self,index):
        if type(index) is not int or not 0<=index<=100000: raise ValueError("Invalid index")
        if self.factor==1: return self.initial
        result=self.initial
        for _ in range(index):
            result=min(self.maximum,result*self.factor)
            if result==self.maximum: break
        return result
    def sequence(self,count):
        if type(count) is not int or not 0<=count<=10000: raise ValueError("Invalid count")
        return tuple(self.value(i) for i in range(count))
    def total(self,count): return sum(self.sequence(count))
    def first_saturated(self):
        if self.factor==1 and self.initial<self.maximum: return None
        result=self.initial;index=0
        while result<self.maximum: result*=self.factor;index+=1
        return index
    def fits(self,count,budget):
        if type(budget) is not int or budget<0: raise ValueError("Invalid budget")
        return self.total(count)<=budget
    def admitted(self,count,budget):
        if type(budget) is not int or budget<0: raise ValueError("Invalid budget")
        used=0
        for i,value in enumerate(self.sequence(count)):
            used+=value
            if used>budget: return i
        return count
    def remaining(self,count,budget):
        if type(budget) is not int or budget<0: raise ValueError("Invalid budget")
        return max(0,budget-self.total(count))
    def peak(self,count): return max(self.sequence(count),default=0)
    def saturated(self,index): return self.value(index)==self.maximum
    def report(self,count,budget):
        return {"total":self.total(count),"peak":self.peak(count),"admitted":self.admitted(count,budget),"remaining":self.remaining(count,budget)}
