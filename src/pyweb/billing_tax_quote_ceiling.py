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
