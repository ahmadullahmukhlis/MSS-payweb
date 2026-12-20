import base64
import binascii

def decode_payload(value, *, maximum=65536, urlsafe=False):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid limit")
    if not isinstance(value,str) or not value.isascii() or len(value)>4*((maximum+2)//3):
        raise ValueError("Invalid encoded payload")
    try:
        result=base64.b64decode(value,altchars=b"-_" if urlsafe else None,validate=True)
    except (ValueError,binascii.Error) as e:
        raise ValueError("Invalid encoded payload") from e
    canonical=(base64.urlsafe_b64encode(result) if urlsafe else base64.b64encode(result)).decode("ascii")
    if len(result)>maximum or canonical!=value: raise ValueError("Invalid encoded payload")
    return result
