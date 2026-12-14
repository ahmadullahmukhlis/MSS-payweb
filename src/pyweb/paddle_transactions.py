"""Bounded transaction history and temporary invoice download links."""
from urllib.parse import urlsplit
from .cashier_paddle import PaddleBilling,_id
class Transactions(PaddleBilling):
    def __init__(self,*args,authorize,**kwargs):
        super().__init__(*args,**kwargs)
        if not callable(authorize):raise TypeError("Policy required")
        self.authorize=authorize
    def _permit(self,user,customer,action):
        _id(customer,"ctm")
        if user is None or self.authorize(user,customer,action) is not True:raise PermissionError("Transaction access denied")
    @staticmethod
    def _summary(row,customer):
        if row.get("customer_id")!=customer:raise PermissionError("Transaction owner mismatch")
        totals=(row.get("details") or {}).get("totals") or {}
        return {"id":_id(row.get("id"),"txn"),"status":row.get("status"),"currency":row.get("currency_code"),"total_minor":totals.get("total")}
    def get(self,user,customer,transaction):
        self._permit(user,customer,"transaction:read")
        row=self._call("GET","/transactions/"+_id(transaction,"txn"))
        result=self._summary(row,customer)
        if result["id"]!=transaction:raise ValueError("Unexpected transaction")
        return result
    def page(self,user,customer,*,limit=20,after=None):
        self._permit(user,customer,"transaction:list")
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
        params={"customer_id":customer,"per_page":limit}
        if after is not None:params["after"]=_id(after,"txn")
        response=self.http.get("/transactions",params=params);response.raise_for_status()
        data=response.json();rows=data.get("data");more=data.get("meta",{}).get("pagination",{}).get("has_more")
        if not isinstance(rows,list) or len(rows)>limit or type(more) is not bool or (more and not rows):raise ValueError("Invalid transaction page")
        result=[self._summary(row,customer) for row in rows]
        if len({r["id"] for r in result})!=len(result) or any(r["id"]==after for r in result):raise ValueError("Invalid cursor")
        return {"data":result,"next_after":result[-1]["id"] if more else None}
    def invoice(self,user,customer,transaction):
        self._permit(user,customer,"transaction:invoice")
        current=self.get(user,customer,transaction)
        if current["status"] not in ("completed","billed"):raise ValueError("Invoice unavailable")
        row=self._call("GET","/transactions/"+transaction+"/invoice")
        url=row.get("url")
        if not isinstance(url,str) or len(url)>8192 or any(ord(c)<=32 or c=="\\" for c in url):raise ValueError("Invalid invoice URL")
        p=urlsplit(url)
        if p.scheme!="https" or p.hostname not in ("paddle-production-invoice-service-pdfs.s3.amazonaws.com","paddle-sandbox-invoice-service-pdfs.s3.amazonaws.com") or p.username or p.password or p.port not in (None,443) or p.fragment:raise ValueError("Untrusted invoice URL")
        return url
