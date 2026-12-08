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
