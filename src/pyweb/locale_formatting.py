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


def normalized_locale(locale):
    import re
    if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{1,8})*",locale):
        raise ValueError("Invalid locale")
    return locale.replace("_","-").lower()

def normalized_catalogs(catalogs):
    result={}
    for locale,entries in catalogs.items():
        key=normalized_locale(locale)
        if key in result or not isinstance(entries,Mapping):
            raise ValueError("Duplicate locale or invalid catalog")
        result[key]=dict(entries)
    return result

def fallback_catalog(catalogs,locale,default="en"):
    catalogs=normalized_catalogs(catalogs)
    result={}
    for name in reversed(locale_chain(normalized_locale(locale),normalized_locale(default))):
        result.update(catalogs.get(name,{}))
    return result

def missing_translation_keys(catalogs,locale,reference="en"):
    catalogs=normalized_catalogs(catalogs)
    return tuple(sorted(set(catalogs[normalized_locale(reference)])-set(catalogs.get(normalized_locale(locale),{}))))

def extra_translation_keys(catalogs,locale,reference="en"):
    catalogs=normalized_catalogs(catalogs)
    return tuple(sorted(set(catalogs.get(normalized_locale(locale),{}))-set(catalogs[normalized_locale(reference)])))

def translation_coverage(catalogs,locale,reference="en"):
    catalogs=normalized_catalogs(catalogs)
    keys=set(catalogs[normalized_locale(reference)])
    return (len(keys & set(catalogs.get(normalized_locale(locale),{}))),len(keys))

def interpolation_keys(template):
    import re
    return tuple(dict.fromkeys(re.findall(r":([A-Za-z_][A-Za-z0-9_]*)",template)))

def placeholder_mismatches(catalogs,locale,reference="en"):
    catalogs=normalized_catalogs(catalogs)
    source=catalogs[normalized_locale(reference)]
    target=catalogs.get(normalized_locale(locale),{})
    return tuple(sorted(k for k in source.keys() & target.keys() if set(interpolation_keys(source[k]))!=set(interpolation_keys(target[k]))))

def render_strict(template,values):
    if set(interpolation_keys(template))-values.keys():
        raise ValueError("Missing interpolation values")
    return interpolate(template,values)

def reverse_local_digits(value):
    return str(value).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹","01234567890123456789"))
