from decimal import Decimal,localcontext,ROUND_HALF_EVEN

def convert_minor(amount,rate,*,source_digits,target_digits):
    if type(amount) is not int or abs(amount)>10**18 or type(source_digits) is not int or type(target_digits) is not int or not 0<=source_digits<=6 or not 0<=target_digits<=6:raise ValueError("Invalid amount or precision")
    if not isinstance(rate,str) or len(rate)>64:raise ValueError("Use a decimal rate string")
    value=Decimal(rate)
    if not value.is_finite() or not Decimal("0.000000000001")<=value<=Decimal("1000000000000") or len(value.as_tuple().digits)>40:raise ValueError("Invalid rate")
    with localcontext() as ctx:
        ctx.prec=100
        target=Decimal(amount)*value*Decimal(10)**(target_digits-source_digits)
        return int(target.quantize(Decimal(1),rounding=ROUND_HALF_EVEN))

def validate_rate(rate):
    from decimal import InvalidOperation
    try:convert_minor(0,rate,source_digits=0,target_digits=0)
    except InvalidOperation:raise ValueError("Invalid rate") from None
    return Decimal(rate)

def exact_target_minor(amount,rate,*,source_digits,target_digits):
    convert_minor(amount,rate,source_digits=source_digits,target_digits=target_digits)
    with localcontext() as ctx:
        ctx.prec=100
        return Decimal(amount)*validate_rate(rate)*Decimal(10)**(target_digits-source_digits)

def rounding_residual(amount,rate,*,source_digits,target_digits):
    options={"source_digits":source_digits,"target_digits":target_digits}
    with localcontext() as ctx:
        ctx.prec=100
        return exact_target_minor(amount,rate,**options)-convert_minor(amount,rate,**options)

def conversion_quote(amount,rate,*,source_digits,target_digits):
    options={"source_digits":source_digits,"target_digits":target_digits}
    return {"source_minor":amount,"target_minor":convert_minor(amount,rate,**options),"rate":str(validate_rate(rate)),**options}

def verify_quote(quote):
    if not isinstance(quote,dict) or set(quote)!={"source_minor","target_minor","rate","source_digits","target_digits"} or type(quote["target_minor"]) is not int:raise ValueError("Invalid quote")
    return quote["target_minor"]==convert_minor(quote["source_minor"],quote["rate"],source_digits=quote["source_digits"],target_digits=quote["target_digits"])

def convert_batch(amounts,rate,*,source_digits,target_digits):
    if not isinstance(amounts,(list,tuple)) or len(amounts)>1000:raise ValueError("Invalid amount selection")
    return tuple(convert_minor(a,rate,source_digits=source_digits,target_digits=target_digits) for a in amounts)

def batch_conversion_report(amounts,rate,*,source_digits,target_digits):
    options={"source_digits":source_digits,"target_digits":target_digits}
    parts=convert_batch(amounts,rate,**options)
    aggregate=convert_minor(sum(amounts),rate,**options)
    return {"parts":parts,"sum":sum(parts),"aggregate":aggregate,"rounding_difference":sum(parts)-aggregate}

def compare_quotes(left,right):
    if not verify_quote(left) or not verify_quote(right) or any(left[k]!=right[k] for k in ("source_minor","source_digits","target_digits")):raise ValueError("Incompatible quotes")
    return right["target_minor"]-left["target_minor"]

def require_target(quote,minimum):
    if type(minimum) is not int or not verify_quote(quote) or quote["target_minor"]<minimum:raise ValueError("Target minimum not met")
    return quote

def quote_difference(quote,actual_minor):
    if type(actual_minor) is not int or not verify_quote(quote):raise ValueError("Invalid reconciliation")
    return actual_minor-quote["target_minor"]

def quote_with_expiry(quote,issued_at,expires_at):
    if not verify_quote(quote) or type(issued_at) is not int or type(expires_at) is not int or not 0<=issued_at<expires_at<=2**63-1: raise ValueError("Invalid quote lifetime")
    return {"quote":dict(quote),"issued_at":issued_at,"expires_at":expires_at}

def quote_is_valid_at(document,now):
    if not isinstance(document,dict) or set(document)!={"quote","issued_at","expires_at"} or type(now) is not int or now<0: raise ValueError("Invalid quote document")
    row=quote_with_expiry(**document)
    return row["issued_at"]<=now<row["expires_at"]

def quote_require_valid_at(document,now):
    if not quote_is_valid_at(document,now): raise ValueError("Quote not valid at requested time")
    return dict(document["quote"])

def quote_fee_target(quote,fee_minor):
    if not verify_quote(quote) or type(fee_minor) is not int or not 0<=fee_minor<=quote["target_minor"]: raise ValueError("Invalid fee")
    return {"gross":quote["target_minor"],"fee":fee_minor,"net":quote["target_minor"]-fee_minor}

def quote_fee_basis_points(quote,basis_points):
    if not verify_quote(quote) or type(basis_points) is not int or not 0<=basis_points<=10000 or quote["target_minor"]<0: raise ValueError("Invalid fee basis points")
    with localcontext() as ctx:
        ctx.prec=100; fee=int((Decimal(quote["target_minor"])*basis_points/10000).quantize(Decimal(1),rounding=ROUND_HALF_EVEN))
    return quote_fee_target(quote,fee)

def quote_reconcile(quote,actual_minor,*,tolerance=0):
    if type(tolerance) is not int or tolerance<0: raise ValueError("Invalid tolerance")
    difference=quote_difference(quote,actual_minor)
    return {"expected":quote["target_minor"],"actual":actual_minor,"difference":difference,"matched":abs(difference)<=tolerance}

def quote_require_reconciled(quote,actual_minor,**policy):
    report=quote_reconcile(quote,actual_minor,**policy)
    if not report["matched"]: raise ValueError("Conversion reconciliation mismatch")
    return report

def quote_digest(quote):
    import json,hashlib
    if not verify_quote(quote): raise ValueError("Invalid quote")
    return hashlib.sha256(json.dumps(quote,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def quote_verify_digest(quote,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(quote_digest(quote),digest): raise ValueError("Quote digest mismatch")
    return dict(quote)

def quote_best_target(quotes):
    if not isinstance(quotes,(list,tuple)) or not 1<=len(quotes)<=100 or any(not verify_quote(q) for q in quotes): raise ValueError("Invalid quotes")
    first=quotes[0]
    if any(any(q[k]!=first[k] for k in ("source_minor","source_digits","target_digits")) for q in quotes): raise ValueError("Incompatible quotes")
    return dict(max(quotes,key=lambda q:q["target_minor"]))
