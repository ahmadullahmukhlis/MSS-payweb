"""UTC epoch-second configuration with explicit supported date bounds."""
from datetime import datetime,timezone,timedelta
import re
_EPOCH=datetime(1970,1,1,tzinfo=timezone.utc)
_MIN=-62135596800
_MAX=253402300799
def epoch_value(value):
    if isinstance(value,str) and re.fullmatch(r"-?[0-9]{1,12}",value): value=int(value)
    if type(value) is not int or not _MIN<=value<=_MAX: raise ValueError("Invalid epoch second")
    return value
def epoch_datetime(value): return _EPOCH+timedelta(seconds=epoch_value(value))
def epoch_from_datetime(value):
    if not isinstance(value,datetime) or value.utcoffset() is None or value.microsecond: raise ValueError("Expected aware whole-second datetime")
    delta=value-_EPOCH
    if delta.microseconds: raise ValueError("Expected whole-second offset")
    return epoch_value(delta.days*86400+delta.seconds)
def epoch_format(value): return epoch_datetime(value).isoformat()
def epoch_shift(value,seconds):
    if type(seconds) is not int: raise ValueError("Invalid shift")
    return epoch_value(epoch_value(value)+seconds)
def epoch_distance(left,right): return epoch_value(right)-epoch_value(left)
def epoch_bounds(value,minimum,maximum):
    n,a,b=map(epoch_value,(value,minimum,maximum))
    if not a<=n<=b: raise ValueError("Outside bounds")
    return n
def epoch_floor(value,interval):
    if type(interval) is not int or not 1<=interval<=86400: raise ValueError("Invalid interval")
    return epoch_value(epoch_value(value)//interval*interval)
def epoch_expired(deadline,now): return epoch_value(now)>=epoch_value(deadline)
def epoch_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:epoch_value(v) for k,v in values.items()}
