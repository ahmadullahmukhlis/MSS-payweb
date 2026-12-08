class ManualClock:
    def __init__(self,start=0):
        if type(start) is not int or start<0:raise ValueError("Invalid start")
        self.current=start
    def __call__(self):return self.current
    def advance(self,seconds):
        if type(seconds) is not int or seconds<0:raise ValueError("Invalid advance")
        self.current+=seconds
        return self.current
    def tick(self,scheduler):
        return scheduler.tick(now=self.current)
