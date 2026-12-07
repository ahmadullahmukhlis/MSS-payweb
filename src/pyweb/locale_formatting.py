from decimal import Decimal
from datetime import date,datetime
from collections.abc import Mapping
def select_locale(requested,supported,default):
    if default not in supported:raise ValueError("Unsupported default")
    lookup={x.lower().replace("_","-"):x for x in supported}
    token=requested.lower().replace("_","-")
    return lookup.get(token,lookup.get(token.split("-")[0],default))
def locale_chain(locale,default):
    token=locale.replace("_","-")
    return tuple(dict.fromkeys((token,token.split("-")[0],default)))
def catalog_lookup(catalogs,locale,key,default="en"):
    for name in locale_chain(locale,default):
        if key in catalogs.get(name,{}):return catalogs[name][key]
    return key
def interpolate(template,values):
    import re
    return re.sub(r":([A-Za-z_][A-Za-z0-9_]*)",lambda m:str(values.get(m[1],m[0])),template)
def plural_category(count,locale):
    if locale.split("-")[0] not in ("en","ps","fa"):raise ValueError("Unsupported locale")
    return "one" if abs(count)==1 else "other"
def plural_message(forms,count,locale):
    category=plural_category(count,locale)
    return interpolate(forms.get(category,forms["other"]),{"count":count})
def direction(locale):
    return "rtl" if locale.lower().replace("_","-").split("-")[0] in {"ps","fa","prs","ar","ur","he"} else "ltr"
def local_digits(value,system="latn"):
    digits={"latn":"0123456789","arab":"٠١٢٣٤٥٦٧٨٩","arabext":"۰۱۲۳۴۵۶۷۸۹"}
    if system not in digits:raise ValueError("Unknown digits")
    return str(value).translate(str.maketrans(digits["latn"],digits[system]))
def format_decimal(value,places=2,*,separator=".",group=","):
    if type(places) is not int or not 0<=places<=12 or separator==group:raise ValueError("Invalid format")
    d=Decimal(str(value))
    if not d.is_finite():raise ValueError("Nonfinite number")
    text=f"{d:,.{places}f}"
    return text.translate(str.maketrans({",":group,".":separator}))
def format_calendar(day,order="ymd",separator="-"):
    values={"y":f"{day.year:04d}","m":f"{day.month:02d}","d":f"{day.day:02d}"}
    if sorted(order)!=["d","m","y"]:raise ValueError("Invalid order")
    return separator.join(values[c] for c in order)
def format_clock(value,twelve_hour=False):
    return value.strftime("%I:%M %p" if twelve_hour else "%H:%M")
def merge_catalogs(*catalogs):
    result={}
    for catalog in catalogs:
        for locale,entries in catalog.items():
            result.setdefault(locale,{}).update(entries)
    return result
