import re
def byte_quantity(value):
    if type(value) is int and 0<=value<=2**63-1: return value
    if not isinstance(value,str): raise ValueError("Invalid byte quantity")
    m=re.fullmatch(r"([0-9]{1,19})(B|KiB|MiB|GiB)",value)
    if not m: raise ValueError("Invalid byte quantity")
    result=int(m[1])*1024**("B","KiB","MiB","GiB").index(m[2])
    if result>2**63-1: raise ValueError("Quantity exceeds limit")
    return result
