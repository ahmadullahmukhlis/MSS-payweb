import re
def byte_quantity(value):
    if type(value) is int and 0<=value<=2**63-1: return value
    if not isinstance(value,str): raise ValueError("Invalid byte quantity")
    m=re.fullmatch(r"([0-9]{1,19})(B|KiB|MiB|GiB|TiB|KB|MB|GB|TB)",value)
    if not m: raise ValueError("Invalid byte quantity")
    units = {"B": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4, "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4}
    result=int(m[1])*units[m[2]]
    if result>2**63-1: raise ValueError("Quantity exceeds limit")
    return result
