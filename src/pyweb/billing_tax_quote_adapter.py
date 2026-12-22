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

def validate_quote(quote):
    if not isinstance(quote,dict) or set(quote)!={"currency","net_minor","tax_minor","total_minor","line_taxes"}:raise ValueError("Invalid tax quote")
    currency=quote["currency"];taxes=quote["line_taxes"]
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper() or any(type(quote[k]) is not int or quote[k]<0 for k in ("net_minor","tax_minor","total_minor")) or not isinstance(taxes,dict) or not 1<=len(taxes)<=500 or any(not isinstance(k,str) or not k or type(v) is not int or v<0 for k,v in taxes.items()) or sum(taxes.values())!=quote["tax_minor"] or quote["net_minor"]+quote["tax_minor"]!=quote["total_minor"]:raise ValueError("Unbalanced tax quote")
    return quote

def line_totals(quote,lines):
    quote=validate_quote(quote);lines=tuple(lines)
    if any(not isinstance(x,TaxLine) or type(x.net_minor) is not int or x.net_minor<0 for x in lines) or len(lines)!=len(quote["line_taxes"]) or {x.identity for x in lines}!=quote["line_taxes"].keys() or sum(x.net_minor for x in lines)!=quote["net_minor"]:raise ValueError("Line mismatch")
    return {x.identity:x.net_minor+quote["line_taxes"][x.identity] for x in lines}

def effective_tax_rate(quote):
    from fractions import Fraction
    q=validate_quote(quote)
    return Fraction(q["tax_minor"],q["net_minor"]) if q["net_minor"] else None

def tax_free_lines(quote):
    return tuple(sorted(k for k,v in validate_quote(quote)["line_taxes"].items() if v==0))

def taxed_lines(quote):
    return tuple(sorted(k for k,v in validate_quote(quote)["line_taxes"].items() if v>0))

def tax_difference(expected,actual):
    a=validate_quote(expected);b=validate_quote(actual)
    if a["currency"]!=b["currency"] or a["net_minor"]!=b["net_minor"] or a["line_taxes"].keys()!=b["line_taxes"].keys():raise ValueError("Incompatible quotes")
    return b["tax_minor"]-a["tax_minor"]

def line_tax_difference(expected,actual):
    tax_difference(expected,actual)
    return {k:actual["line_taxes"][k]-v for k,v in expected["line_taxes"].items()}

def require_tax_budget(quote,maximum):
    q=validate_quote(quote)
    if type(maximum) is not int or maximum<0 or q["tax_minor"]>maximum:raise ValueError("Tax budget exceeded")
    return q

def tax_report(quote,lines):
    return {"quote":validate_quote(quote),"line_totals":line_totals(quote,lines),"taxed":taxed_lines(quote),"untaxed":tax_free_lines(quote)}

def quote_checked_tax(provider,currency,lines,*,jurisdiction,maximum_tax):
    from itertools import islice
    lines=tuple(islice(lines,501))
    if len(lines)>500:raise ValueError("Too many tax lines")
    if type(maximum_tax) is not int or maximum_tax<0:raise ValueError("Invalid tax budget")
    return require_tax_budget(quote_tax(provider,currency,lines,jurisdiction=jurisdiction),maximum_tax)

def tax_line_inventory(lines):
    rows=tuple(islice(lines,501))
    if not 1<=len(rows)<=500 or any(not isinstance(v,TaxLine) or not _label(v.identity) or not _label(v.tax_code) or type(v.net_minor) is not int or not 0<=v.net_minor<=10**15 for v in rows) or len({v.identity for v in rows})!=len(rows) or sum(v.net_minor for v in rows)>10**15:raise ValueError('Invalid lines')
    return rows

def tax_code_breakdown(quote,lines):
    rows=tax_line_inventory(lines);line_totals(quote,rows);out={}
    for row in rows:
        v=out.setdefault(row.tax_code,{'net_minor':0,'tax_minor':0,'total_minor':0})
        tax=quote['line_taxes'][row.identity];v['net_minor']+=row.net_minor;v['tax_minor']+=tax;v['total_minor']+=row.net_minor+tax
    return out

def tax_require_exempt_codes(quote,lines,codes):
    rows=tax_code_breakdown(quote,lines)
    if not isinstance(codes,(tuple,list)) or len(codes)>500 or not set(codes)<=rows.keys():raise ValueError('Invalid exempt codes')
    if any(rows[k]['tax_minor'] for k in codes):raise ValueError('Exempt code taxed')
    return rows

def tax_line_budget(quote,limits):
    q=validate_quote(quote)
    if not isinstance(limits,dict) or limits.keys()!=q['line_taxes'].keys() or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid line budgets')
    return tuple(k for k,v in q['line_taxes'].items() if v>limits[k])

def tax_require_line_budget(quote,limits):
    if tax_line_budget(quote,limits):raise ValueError('Line tax exceeds budget')
    return validate_quote(quote)

def tax_quote_snapshot(quote,lines):
    rows=tax_line_inventory(lines);line_totals(quote,rows)
    return {'quote':{**quote,'line_taxes':dict(quote['line_taxes'])},'lines':[{'identity':v.identity,'net_minor':v.net_minor,'tax_code':v.tax_code} for v in rows]}

def tax_quote_snapshot_restore(document):
    if not isinstance(document,dict) or set(document)!={'quote','lines'} or not isinstance(document['lines'],list) or len(document['lines'])>500:raise ValueError('Invalid snapshot')
    rows=tax_line_inventory(TaxLine(**v) for v in document['lines'])
    return tax_quote_snapshot(document['quote'],rows)

def tax_quote_snapshot_digest(document):
    import json,hashlib
    return hashlib.sha256(json.dumps(tax_quote_snapshot_restore(document),sort_keys=True).encode()).hexdigest()

def tax_quote_snapshot_verify(document,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(tax_quote_snapshot_digest(document),digest):raise ValueError('Quote mismatch')
    return tax_quote_snapshot_restore(document)

def tax_quote_reconcile(expected,actual,*,maximum_delta=0):
    if type(maximum_delta) is not int or maximum_delta<0:raise ValueError('Invalid tolerance')
    a,b=map(tax_quote_snapshot_restore,(expected,actual))
    if a['lines']!=b['lines']:raise ValueError('Tax lines changed')
    delta=line_tax_difference(a['quote'],b['quote'])
    if sum(abs(v) for v in delta.values())>maximum_delta:raise ValueError('Tax reconciliation failed')
    return {'delta':delta,'total_delta':sum(delta.values())}
