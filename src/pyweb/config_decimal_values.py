from decimal import Decimal, InvalidOperation
def decimal_value(value, *, minimum=None, maximum=None):
    if isinstance(value,bool) or not isinstance(value,(str,int,Decimal)) or len(str(value))>128:
        raise ValueError("Invalid decimal")
    try: result=Decimal(value)
    except InvalidOperation as e: raise ValueError("Invalid decimal") from e
    if not result.is_finite() or (minimum is not None and result<minimum) or (maximum is not None and result>maximum):
        raise ValueError("Decimal outside limits")
    return result
