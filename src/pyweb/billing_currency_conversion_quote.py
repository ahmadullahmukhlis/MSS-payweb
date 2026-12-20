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
