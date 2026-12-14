class AuthorizedSearch:
    def __init__(self,index,principal,authorize,*,scan_limit=100):
        if not callable(authorize) or type(scan_limit) is not int or not 1<=scan_limit<=100:raise ValueError("Invalid search policy")
        self.index,self.principal,self.authorize,self.scan_limit=index,principal,authorize,scan_limit
    def search(self,vector,limit=5):
        if type(limit) is not int or not 1<=limit<=self.scan_limit:raise ValueError("Invalid limit")
        hits=self.index.search(vector,self.scan_limit)
        return [hit for hit in hits if self.authorize(self.principal,hit["id"]) is True][:limit]
