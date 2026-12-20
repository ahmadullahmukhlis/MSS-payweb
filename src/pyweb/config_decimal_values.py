from decimal import Decimal, InvalidOperation
def decimal_value(value, *, minimum=None, maximum=None):
    if isinstance(value,bool) or not isinstance(value,(str,int,Decimal)) or len(str(value))>128:
        raise ValueError("Invalid decimal")
    for bound in (minimum,maximum):
        if bound is not None and (isinstance(bound,bool) or not isinstance(bound,(int,Decimal)) or not Decimal(bound).is_finite()):
            raise ValueError("Invalid decimal bound")
    if minimum is not None and maximum is not None and minimum>maximum:
        raise ValueError("Reversed decimal bounds")
    try: result=Decimal(value)
    except InvalidOperation as e: raise ValueError("Invalid decimal") from e
    if not result.is_finite() or (minimum is not None and result<minimum) or (maximum is not None and result>maximum):
        raise ValueError("Decimal outside limits")
    return result
