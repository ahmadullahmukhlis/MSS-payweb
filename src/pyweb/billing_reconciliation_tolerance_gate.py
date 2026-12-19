"""Use ledger reconciliation but assess each exception, not only net differences."""
from itertools import islice
import re
from .billing_ledger_validation import reconcile
def reconciliation_gate(expected,actual,*,tolerances,maximum=1000):
    if not isinstance(tolerances,dict) or not 1<=len(tolerances)<=100 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Z]{3}",k) or type(v) is not int or not 0<=v<=10**15 for k,v in tolerances.items()) or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid reconciliation policy")
    left=list(islice(expected,maximum+1));right=list(islice(actual,maximum+1))
    if len(left)>maximum or len(right)>maximum: raise ValueError("Ledger inventory exceeded")
    result=reconcile(left,right)
    if not set(result["difference_minor"])<=tolerances.keys(): raise ValueError("Unconfigured currency")
    accepted=[];rejected=[]
    for item in result["exceptions"]:
        a,b=item["expected"],item["actual"]
        within=a is not None and b is not None and a[0]==b[0] and abs(a[1]-b[1])<=tolerances[a[0]]
        (accepted if within else rejected).append(item["reference"])
    return {"ready":not rejected,"matched":tuple(result["matched"]),"within_tolerance":tuple(accepted),"rejected":tuple(rejected),"difference_minor":result["difference_minor"]}
