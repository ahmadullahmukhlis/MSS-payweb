from pathlib import Path
from io import BytesIO
from gettext import GNUTranslations,NullTranslations
from threading import RLock
import re

def locale_name(locale):
    if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{2,8}){0,4}",locale):raise ValueError("Invalid locale")
    return locale.replace("_","-").lower()

def domain_name(domain):
    if not isinstance(domain,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",domain):raise ValueError("Invalid domain")
    return domain

class GettextCatalogs:
    def __init__(self,root,*,fallback="en",maximum=4194304):
        if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid catalog budget")
        self.root=Path(root).resolve()
        self.fallback=locale_name(fallback)
        self.maximum=maximum
        self._cache={}
        self._lock=RLock()
    def path(self,locale,domain="messages"):
        path=(self.root/locale_name(locale)/"LC_MESSAGES"/(domain_name(domain)+".mo")).resolve()
        if not path.is_relative_to(self.root):raise ValueError("Catalog escaped root")
        return path
    def load(self,locale,domain="messages"):
        key=locale_name(locale),domain_name(domain)
        with self._lock:
            if key not in self._cache:
                try:
                    with self.path(*key).open("rb") as f:raw=f.read(self.maximum+1)
                except FileNotFoundError:
                    value=NullTranslations()
                else:
                    if len(raw)>self.maximum:raise ValueError("Catalog exceeds budget")
                    value=GNUTranslations(BytesIO(raw))
                self._cache[key]=value
            return self._cache[key]
    def translator(self,locale,domain="messages"):
        from copy import copy
        value=copy(self.load(locale,domain))
        if locale_name(locale)!=self.fallback:value.add_fallback(self.load(self.fallback,domain))
        return value
    def gettext(self,locale,message,domain="messages"):
        return self.translator(locale,domain).gettext(message)
    def ngettext(self,locale,singular,plural,count,domain="messages"):
        return self.translator(locale,domain).ngettext(singular,plural,count)
    def pgettext(self,locale,context,message,domain="messages"):
        return self.translator(locale,domain).pgettext(context,message)
    def npgettext(self,locale,context,singular,plural,count,domain="messages"):
        return self.translator(locale,domain).npgettext(context,singular,plural,count)
    def reload(self,locale,domain="messages"):
        key=locale_name(locale),domain_name(domain)
        with self._lock:
            previous=self._cache.pop(key,None)
            try:return self.load(*key)
            except Exception:
                if previous is not None:self._cache[key]=previous
                raise
    def clear(self):
        with self._lock:self._cache.clear()
