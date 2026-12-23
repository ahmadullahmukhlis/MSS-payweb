"""Apply application-configured tax ceilings to a provider quote."""
from itertools import islice
from .billing_tax_quote_adapter import quote_tax,TaxLine

def capped_tax_quote(provider,currency,lines,*,jurisdiction,maximum_tax_bps,maximum_total_minor=10**15,maximum_tax_minor=None):
    if type(maximum_tax_bps) is not int or not 0<=maximum_tax_bps<=100000 or type(maximum_total_minor) is not int or not 0<=maximum_total_minor<=10**15:
        raise ValueError("Invalid quote ceiling")
    if maximum_tax_minor is not None and (type(maximum_tax_minor) is not int or not 0<=maximum_tax_minor<=10**15):
        raise ValueError("Invalid tax budget")
    rows=list(islice(lines,501))
    if not 1<=len(rows)<=500 or any(not isinstance(r,TaxLine) or type(r.net_minor) is not int or not 0<=r.net_minor<=10**15 for r in rows):
        raise ValueError("Invalid tax lines")
    if sum(r.net_minor for r in rows)>maximum_total_minor: raise ValueError("Net exceeds ceiling")
    quote=quote_tax(provider,currency,rows,jurisdiction=jurisdiction,maximum_total_minor=maximum_total_minor)
    for row in rows:
        if quote["line_taxes"][row.identity]*10000>row.net_minor*maximum_tax_bps:
            raise ValueError("Line tax exceeds ceiling")
    if quote["total_minor"]>maximum_total_minor: raise ValueError("Quote total exceeds ceiling")
    if maximum_tax_minor is not None and quote["tax_minor"]>maximum_tax_minor:
        raise ValueError("Aggregate tax exceeds ceiling")
    return quote

def tax_ceiling_policy(*,maximum_tax_bps,maximum_total_minor=10**15,maximum_tax_minor=None):
    if type(maximum_tax_bps) is not int or not 0<=maximum_tax_bps<=100000 or type(maximum_total_minor) is not int or not 0<=maximum_total_minor<=10**15 or maximum_tax_minor is not None and (type(maximum_tax_minor) is not int or not 0<=maximum_tax_minor<=10**15):raise ValueError('Invalid tax ceiling')
    return {'maximum_tax_bps':maximum_tax_bps,'maximum_total_minor':maximum_total_minor,'maximum_tax_minor':maximum_tax_minor}

def tax_code_policy(lines,limits):
    from .billing_tax_quote_adapter import tax_line_inventory
    rows=tax_line_inventory(lines)
    if not isinstance(limits,dict) or limits.keys()!={r.tax_code for r in rows} or any(type(v) is not int or not 0<=v<=100000 for v in limits.values()):raise ValueError('Invalid tax code ceilings')
    return dict(limits)

def tax_line_caps(lines,limits):
    from .billing_tax_quote_adapter import tax_line_inventory
    rows=tax_line_inventory(lines);caps=tax_code_policy(rows,limits)
    return {r.identity:r.net_minor*caps[r.tax_code]//10000 for r in rows}

def tax_ceiling_preflight(lines,**policy):
    from .billing_tax_quote_adapter import tax_line_inventory
    p=tax_ceiling_policy(**policy);rows=tax_line_inventory(lines);net=sum(r.net_minor for r in rows)
    if net>p['maximum_total_minor']:raise ValueError('Net exceeds ceiling')
    cap=sum(r.net_minor*p['maximum_tax_bps']//10000 for r in rows)
    cap=min(cap,p['maximum_total_minor']-net,p['maximum_tax_minor'] if p['maximum_tax_minor'] is not None else cap)
    return {'net_minor':net,'maximum_tax_minor':cap,'maximum_total_minor':net+cap}

def tax_ceiling_report(quote,lines,**policy):
    from .billing_tax_quote_adapter import validate_quote,line_totals,tax_line_inventory
    rows=tax_line_inventory(lines);q=validate_quote(quote);line_totals(q,rows);p=tax_ceiling_policy(**policy);pre=tax_ceiling_preflight(rows,**p)
    violations=tuple(r.identity for r in rows if q['line_taxes'][r.identity]*10000>r.net_minor*p['maximum_tax_bps'])
    return {**pre,'violations':violations,'tax_within_budget':q['tax_minor']<=pre['maximum_tax_minor'],'total_within_budget':q['total_minor']<=p['maximum_total_minor']}

def require_tax_ceiling(quote,lines,**policy):
    report=tax_ceiling_report(quote,lines,**policy)
    if report['violations'] or not report['tax_within_budget'] or not report['total_within_budget']:raise ValueError('Tax ceiling exceeded')
    return quote

def require_tax_code_ceiling(quote,lines,limits):
    from .billing_tax_quote_adapter import tax_line_inventory,line_totals,tax_require_line_budget
    rows=tax_line_inventory(lines);line_totals(quote,rows)
    return tax_require_line_budget(quote,tax_line_caps(rows,limits))

def code_capped_tax_quote(provider,currency,lines,*,jurisdiction,code_limits,**policy):
    from .billing_tax_quote_adapter import tax_line_inventory
    rows=tax_line_inventory(lines);tax_code_policy(rows,code_limits);tax_ceiling_preflight(rows,**policy)
    quote=capped_tax_quote(provider,currency,rows,jurisdiction=jurisdiction,**policy)
    return require_tax_code_ceiling(quote,rows,code_limits)

def tax_ceiling_headroom(quote,lines,**policy):
    require_tax_ceiling(quote,lines,**policy);pre=tax_ceiling_preflight(lines,**policy)
    return pre['maximum_tax_minor']-quote['tax_minor']

def tax_quote_within_code_budget(quote,lines,limits):
    from .billing_tax_quote_adapter import tax_line_inventory,line_totals
    rows=tax_line_inventory(lines);line_totals(quote,rows);caps=tax_line_caps(rows,limits)
    return all(quote['line_taxes'][k]<=v for k,v in caps.items())
