from dataclasses import dataclass

@dataclass(frozen=True)
class WorkerCapacity:
    slots: int
    reserved: int = 0
    def __post_init__(self):
        if type(self.slots) is not int or type(self.reserved) is not int or not 0<=self.reserved<=self.slots or self.slots<1:
            raise ValueError("Invalid worker capacity")
    def available(self, running):
        if type(running) is not int or running<0: raise ValueError("Invalid running count")
        return max(0,self.slots-self.reserved-running)
    def can_accept(self,running):
        return self.available(running)>0
    def allocation(self,running,pending):
        if type(pending) is not int or pending<0: raise ValueError("Invalid pending count")
        return min(pending,self.available(running))

    def utilization(self,running):
        self.available(running)
        usable=self.slots-self.reserved
        return running/usable if usable else None

    def saturated(self,running):
        return not self.can_accept(running)
