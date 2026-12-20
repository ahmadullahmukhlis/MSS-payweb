import unicodedata

def text_length(value, *, minimum=0, maximum=4096, normalization="NFC"):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:
        raise ValueError("Invalid bounds")
    if normalization not in ("NFC","NFD","NFKC","NFKD"):
        raise ValueError("Invalid normalization")
    if not isinstance(value,str): return False
    return minimum<=len(unicodedata.normalize(normalization,value))<=maximum

def contains_control(value, *, allow_line_breaks=False):
    if not isinstance(value,str): raise TypeError("Expected text")
    return any(unicodedata.category(c)=="Cc" and not (allow_line_breaks and c in "\n\r\t") for c in value)
