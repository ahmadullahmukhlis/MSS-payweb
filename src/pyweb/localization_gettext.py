from pathlib import Path
from io import BytesIO
from gettext import GNUTranslations,NullTranslations
from threading import RLock
from collections import OrderedDict
from copy import deepcopy
import re

def locale_name(locale):
    if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{2,8}){0,4}",locale):raise ValueError("Invalid locale")
    return locale.replace("_","-").lower()

def domain_name(domain):
    if not isinstance(domain,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",domain):raise ValueError("Invalid domain")
    return domain

class GettextCatalogs:
    def __init__(self,root,*,fallback="en",maximum=4194304,cache_capacity=64):
        if type(cache_capacity) is not int or not 1<=cache_capacity<=256:raise ValueError("Invalid cache capacity")
        self.cache_capacity=cache_capacity
        if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid catalog budget")
        self.root=Path(root).resolve()
        self.fallback=locale_name(fallback)
        self.maximum=maximum
        self._cache=OrderedDict()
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
            self._cache.move_to_end(key)
            while len(self._cache)>self.cache_capacity:self._cache.popitem(last=False)
            return deepcopy(self._cache[key])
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
            previous=self._cache.copy()
            self._cache.pop(key,None)
            try:return self.load(*key)
            except Exception:
                self._cache=previous
                raise
    def clear(self):
        with self._lock:self._cache.clear()


    def _selection(self,entries):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=256:
            raise ValueError("Invalid catalog selection")
        rows=[]
        for entry in entries:
            if not isinstance(entry,(list,tuple)) or len(entry)!=2:
                raise ValueError("Expected locale-domain pair")
            rows.append((locale_name(entry[0]),domain_name(entry[1])))
        if len(set(rows))!=len(rows):raise ValueError("Duplicate catalog")
        return tuple(rows)

    def cache_inventory(self):
        with self._lock:
            return {"capacity":self.cache_capacity,"cached":tuple(self._cache)}

    def is_cached(self,locale,domain="messages"):
        key=locale_name(locale),domain_name(domain)
        with self._lock:return key in self._cache

    def exists(self,locale,domain="messages"):
        return self.path(locale,domain).is_file()

    def forget(self,locale,domain="messages"):
        key=locale_name(locale),domain_name(domain)
        with self._lock:return self._cache.pop(key,None) is not None

    def forget_many(self,entries):
        rows=self._selection(entries)
        with self._lock:return tuple(key for key in rows if self._cache.pop(key,None) is not None)

    def preload(self,entries):
        rows=self._selection(entries)
        with self._lock:
            previous=self._cache.copy()
            try:
                for key in rows:self.load(*key)
            except Exception:
                self._cache=previous
                raise
            return rows

    def reload_many(self,entries):
        rows=self._selection(entries)
        with self._lock:
            previous=self._cache.copy()
            try:return {key:self.reload(*key) for key in rows}
            except Exception:
                self._cache=previous
                raise

    def catalog_sizes(self,entries):
        rows=self._selection(entries)
        result={}
        for key in rows:
            try:result[key]=self.path(*key).stat().st_size
            except FileNotFoundError:result[key]=None
        return result

    def gettext_many(self,locale,messages,domain="messages"):
        if not isinstance(messages,(list,tuple)) or not 1<=len(messages)<=1000 or any(
            not isinstance(m,str) or len(m)>8192 for m in messages):
            raise ValueError("Invalid message selection")
        catalog=self.translator(locale,domain)
        return tuple(catalog.gettext(m) for m in messages)

    def ngettext_many(self,locale,entries,domain="messages"):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=1000:
            raise ValueError("Invalid plural selection")
        rows=[]
        for row in entries:
            if not isinstance(row,(list,tuple)) or len(row)!=3 or any(
                not isinstance(v,str) or len(v)>8192 for v in row[:2]) or type(row[2]) is not int:
                raise ValueError("Invalid plural entry")
            rows.append(tuple(row))
        catalog=self.translator(locale,domain)
        return tuple(catalog.ngettext(*row) for row in rows)
