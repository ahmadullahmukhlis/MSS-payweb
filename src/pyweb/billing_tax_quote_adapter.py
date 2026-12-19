from dataclasses import dataclass
from itertools import islice
@dataclass(frozen=True)
class TaxLine:
    identity:str
    net_minor:int
    tax_code:str
def _label(value):
    return isinstance(value,str) and 1<=len(value)<=160 and bool(value.strip()) and all(ord(c)>=32 and ord(c)!=127 for c in value)
def quote_tax(provider,currency,lines,*,jurisdiction,maximum_total_minor=10**15):
    if not callable(provider) or not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or type(maximum_total_minor) is not int or not 0<=maximum_total_minor<=10**15: raise ValueError("Invalid quote policy")
    lines=tuple(islice(lines,501))
    if not 1<=len(lines)<=500 or not _label(jurisdiction): raise ValueError("Invalid quote")
    if any(not isinstance(x,TaxLine) or not _label(x.identity) or type(x.net_minor) is not int or not 0<=x.net_minor<=maximum_total_minor or not _label(x.tax_code) for x in lines) or len({x.identity for x in lines})!=len(lines): raise ValueError("Invalid tax lines")
    net=sum(x.net_minor for x in lines)
    if net>maximum_total_minor: raise ValueError("Net exceeds quote budget")
    taxes=provider(currency.upper(),lines,jurisdiction)
    if not isinstance(taxes,dict) or set(taxes)!={x.identity for x in lines} or any(type(v) is not int or not 0<=v<=maximum_total_minor for v in taxes.values()): raise ValueError("Invalid provider quote")
    tax=sum(taxes.values())
    if net+tax>maximum_total_minor: raise ValueError("Total exceeds quote budget")
    return {"currency":currency.upper(),"net_minor":net,"tax_minor":tax,"total_minor":net+tax,"line_taxes":dict(taxes)}
