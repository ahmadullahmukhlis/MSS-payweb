"""Bounded transaction history and temporary invoice download links."""
from urllib.parse import urlsplit
from .cashier_paddle import PaddleBilling,_id
from .orm_tools import sync_call

class Transactions(PaddleBilling):
    def __init__(self,*args,authorize,**kwargs):
        if not callable(authorize):raise TypeError("Policy required")
        super().__init__(*args,**kwargs)
        self.authorize=authorize
    def _permit(self,user,customer,action):
        _id(customer,"ctm")
        if user is None or sync_call(self.authorize,user,customer,action) is not True:raise PermissionError("Transaction access denied")
    @staticmethod
    def _summary(row,customer):
        if not isinstance(row,dict):raise ValueError('Invalid transaction row')
        if row.get("customer_id")!=customer:raise PermissionError("Transaction owner mismatch")
        details=row.get('details')
        if details is not None and not isinstance(details,dict):raise ValueError('Invalid transaction details')
        totals=(details or {}).get('totals')
        if totals is not None and not isinstance(totals,dict):raise ValueError('Invalid transaction totals')
        totals=totals or {}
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
        data=response.json()
        if not isinstance(data,dict) or not isinstance(data.get('meta'),dict) or not isinstance(data['meta'].get('pagination'),dict):raise ValueError('Invalid transaction envelope')
        rows=data.get('data');more=data['meta']['pagination'].get('has_more')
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
        if not isinstance(url,str) or len(url)>8192 or any(ord(c)<=32 or ord(c)==127 or c=="\\" for c in url):raise ValueError("Invalid invoice URL")
        p=urlsplit(url)
        if p.scheme!="https" or p.hostname not in ("paddle-production-invoice-service-pdfs.s3.amazonaws.com","paddle-sandbox-invoice-service-pdfs.s3.amazonaws.com") or p.username or p.password or p.port not in (None,443) or p.fragment:raise ValueError("Untrusted invoice URL")
        return url

def transaction_minor(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})',value) or not -2**63<=int(value)<2**63:raise ValueError('Invalid transaction total')
    return int(value)

def validate_transaction_summary(row):
    import re
    if not isinstance(row,dict) or set(row)!={'id','status','currency','total_minor'} or not isinstance(row['status'],str) or not row['status'] or not isinstance(row['currency'],str) or not re.fullmatch(r'[A-Z]{3}',row['currency']):raise ValueError('Invalid transaction summary')
    _id(row['id'],'txn');transaction_minor(row['total_minor'])
    return dict(row)

def transaction_page_contract(page):
    if not isinstance(page,dict) or set(page)!={'data','next_after'} or not isinstance(page['data'],list) or len(page['data'])>100:raise ValueError('Invalid transaction page')
    rows=[validate_transaction_summary(v) for v in page['data']];ids=[v['id'] for v in rows];cursor=page['next_after']
    if len(set(ids))!=len(ids) or cursor is not None and (not ids or cursor!=ids[-1]):raise ValueError('Invalid transaction cursor')
    return {'data':rows,'next_after':cursor}

def transaction_pages(service,user,customer,*,limit=20,after=None,max_pages=10):
    if not isinstance(service,Transactions) or type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page policy')
    seen=set()
    for _ in range(max_pages):
        page=transaction_page_contract(service.page(user,customer,limit=limit,after=after))
        ids={r['id'] for r in page['data']}
        if seen&ids or after in ids:raise ValueError('Repeated transaction')
        seen.update(ids);yield page
        if page['next_after'] is None:return
        after=page['next_after']

def transaction_collect(pages,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid transaction budget')
    rows=[];seen=set();cursor=None;count=0;complete=False
    for page in islice(pages,101):
        if count>=100 or complete:raise ValueError('Invalid page sequence')
        page=transaction_page_contract(page);count+=1
        for row in page['data']:
            if row['id'] in seen:raise ValueError('Duplicate transaction')
            seen.add(row['id']);rows.append(row)
        if len(rows)>maximum:raise ValueError('Transaction budget exceeded')
        cursor=page['next_after'];complete=cursor is None
    return {'data':rows,'next_after':cursor,'complete':complete,'pages':count}

def transaction_currency_totals(rows):
    from collections import defaultdict
    from itertools import islice
    result=defaultdict(int);seen=set()
    for i,row in enumerate(islice(rows,10001)):
        if i>=10000:raise ValueError('Transaction budget exceeded')
        row=validate_transaction_summary(row)
        if row['id'] in seen:raise ValueError('Duplicate transaction')
        seen.add(row['id']);result[row['currency']]+=transaction_minor(row['total_minor'])
    return dict(result)

def transaction_status_counts(rows):
    from collections import Counter
    from itertools import islice
    values=tuple(islice(rows,10001))
    if len(values)>10000:raise ValueError('Transaction budget exceeded')
    transaction_currency_totals(values)
    return dict(Counter(r['status'] for r in values))

def transaction_select_status(rows,statuses):
    from itertools import islice
    if not isinstance(statuses,(tuple,list)) or not statuses or any(not isinstance(v,str) or not v for v in statuses):raise ValueError('Invalid status selection')
    values=tuple(islice(rows,10001));transaction_currency_totals(values)
    return tuple(dict(r) for r in values if r['status'] in statuses)

def transaction_history_report(result):
    if not isinstance(result,dict) or not isinstance(result.get('data'),list) or type(result.get('complete')) is not bool:raise ValueError('Invalid history')
    return {'count':len(result['data']),'complete':result['complete'],'totals':transaction_currency_totals(result['data']),'statuses':transaction_status_counts(result['data']),'next_after':result.get('next_after')}

def inspect_transaction_history(service,user,customer,*,maximum=1000,**options):
    return transaction_history_report(transaction_collect(transaction_pages(service,user,customer,**options),maximum=maximum))
