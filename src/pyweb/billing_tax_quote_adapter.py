from dataclasses import dataclass

@dataclass(frozen=True)
class TaxLine:
    identity:str
    net_minor:int
    tax_code:str

def quote_tax(provider,currency,lines,*,jurisdiction):
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha():raise ValueError("Invalid currency")
    lines=tuple(lines)
    if not 1<=len(lines)<=500 or not isinstance(jurisdiction,str) or not jurisdiction:raise ValueError("Invalid quote")
    if any(not isinstance(x,TaxLine) or not x.identity or type(x.net_minor) is not int or x.net_minor<0 or not x.tax_code for x in lines) or len({x.identity for x in lines})!=len(lines):raise ValueError("Invalid tax lines")
    taxes=provider(currency.upper(),lines,jurisdiction)
    if not isinstance(taxes,dict) or set(taxes)!={x.identity for x in lines} or any(type(v) is not int or v<0 for v in taxes.values()):raise ValueError("Invalid provider quote")
    net=sum(x.net_minor for x in lines)
    tax=sum(taxes.values())
    return {"currency":currency.upper(),"net_minor":net,"tax_minor":tax,"total_minor":net+tax,"line_taxes":dict(taxes)}
