"""Request-independent, JSON-based translation with explicit locale fallback."""
import json
from collections import OrderedDict
from decimal import Decimal
import re
from pathlib import Path
from threading import RLock
from types import MappingProxyType

_LOCALE = re.compile(r'[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{2,8})*\Z')
_PARAMETER = re.compile(r'(?<![\w:]):([A-Za-z_][A-Za-z0-9_]*)')


class Translator:
    def __init__(self, directory='lang', fallback='en', *, max_cached_locales=64):
        if type(max_cached_locales) is not int or not 1<=max_cached_locales<=256:
            raise ValueError('Invalid locale cache capacity')
        self.max_cached_locales=max_cached_locales
        self.directory = Path(directory).resolve()
        self.fallback = self._locale(fallback)
        self._cache = OrderedDict()
        self._lock = RLock()

    @staticmethod
    def _locale(locale):
        if not isinstance(locale, str) or len(locale)>128 or not _LOCALE.fullmatch(locale):
            raise ValueError('Invalid locale')
        return locale.replace('_', '-').lower()

    def catalog(self, locale):
        locale = self._locale(locale)
        with self._lock:
            if locale not in self._cache:
                path = (self.directory / (locale + '.json')).resolve()
                if path.parent != self.directory:
                    raise ValueError('Invalid catalog path')
                if not path.is_file():
                    data = {}
                else:
                    def unique_pairs(pairs):
                        result={}
                        for key,value in pairs:
                            if key in result:raise ValueError("Duplicate translation key")
                            result[key]=value
                        return result
                    with path.open("rb") as stream:
                        raw=stream.read(4*1024*1024+1)
                    if len(raw)>4*1024*1024:raise ValueError("Translation catalog exceeds byte budget")
                    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
                    if not isinstance(data, dict) or any(not isinstance(v, str) for v in data.values()):
                        raise ValueError('Translation catalog must map keys to strings')
                    try:
                        for key,value in data.items():
                            key.encode("utf-8")
                            value.encode("utf-8")
                    except UnicodeEncodeError:
                        raise ValueError("Invalid Unicode in translation catalog") from None
                self._cache[locale] = MappingProxyType(data)
            self._cache.move_to_end(locale)
            while len(self._cache)>self.max_cached_locales:
                self._cache.popitem(last=False)
            return self._cache[locale]

    def reload(self,locale):
        """Reload a catalog, preserving the previous cached snapshot on error."""
        locale=self._locale(locale)
        with self._lock:
            previous=self._cache.copy()
            self._cache.pop(locale,None)
            try:
                return self.catalog(locale)
            except Exception:
                self._cache.clear()
                self._cache.update(previous)
                raise

    def reload_many(self,locales):
        """Reload selected catalogs together, restoring all cached entries on error."""
        if not isinstance(locales,(list,tuple)) or len(locales)>64:
            raise ValueError("Invalid locale selection")
        names=[self._locale(locale) for locale in locales]
        if len(set(names))!=len(names):raise ValueError("Duplicate locale selection")
        with self._lock:
            previous=dict(self._cache)
            try:
                return {name:self.reload(name) for name in names}
            except Exception:
                self._cache.clear()
                self._cache.update(previous)
                raise

    def clear(self):
        with self._lock:
            self._cache.clear()

    def cache_inventory(self):
        """Return metadata only, in least- to most-recently used order."""
        with self._lock:
            return {"capacity":self.max_cached_locales,"cached":len(self._cache),
                    "locales":tuple(self._cache)}

    def cached_locales(self):
        """Return an immutable snapshot of the currently cached locale names."""
        with self._lock:
            return tuple(sorted(self._cache))

    def available_locales(self):
        """List normalized catalog filenames without reading their contents."""
        locales=set()
        for path in self.directory.glob("*.json"):
            if not path.is_file() or path.resolve().parent!=self.directory:continue
            try:locale=self._locale(path.stem)
            except ValueError:continue
            if path.name==locale+".json":locales.add(locale)
        return sorted(locales)

    def keys(self,locale,*,prefix=None):
        """Return sorted exact-catalog keys with optional literal prefix matching."""
        if prefix is not None and not isinstance(prefix,str):raise ValueError("Invalid translation prefix")
        return sorted(key for key in self.catalog(locale) if prefix is None or key.startswith(prefix))

    def coverage_many(self,locales,*,reference=None):
        """Compare selected catalogs to one reference under the catalog lock."""
        names=self._selected_locales(locales)
        with self._lock:
            return {name:self.coverage(name,reference=reference) for name in names}

    def coverage(self,locale,*,reference=None):
        """Return exact-catalog key coverage against an explicit reference."""
        reference=self.fallback if reference is None else reference
        expected=self.catalog(reference)
        actual=self.catalog(locale)
        common=expected.keys() & actual.keys()
        return {"expected":len(expected),"translated":len(common),
                "missing":sorted(expected.keys()-actual.keys()),
                "extra":sorted(actual.keys()-expected.keys())}

    def parameters(self,key,*,locale=None):
        """Return distinct placeholders in the resolved translation."""
        with self._lock:
            language=self.source_locale(key,locale=locale)
            if language is None:return []
            return sorted(set(_PARAMETER.findall(self.catalog(language)[key])))

    def missing_parameters(self,key,*,locale=None,**parameters):
        """Return required placeholder names absent from the provided values."""
        return sorted(set(self.parameters(key,locale=locale))-parameters.keys())

    def parameter_mismatches(self,locale,*,reference=None):
        """Report missing and additional placeholders in shared translation keys."""
        reference=self.fallback if reference is None else reference
        with self._lock:
            expected=self.catalog(reference)
            actual=self.catalog(locale)
        mismatches={}
        for key in sorted(expected.keys() & actual.keys()):
            required=set(_PARAMETER.findall(expected[key]))
            supplied=set(_PARAMETER.findall(actual[key]))
            if required!=supplied:
                mismatches[key]={"missing":sorted(required-supplied),"extra":sorted(supplied-required)}
        return mismatches

    def extra_keys(self,locale,*,reference=None):
        """Report keys in the selected catalog absent from the reference catalog."""
        reference=self.fallback if reference is None else reference
        return sorted(self.catalog(locale).keys()-self.catalog(reference).keys())

    def missing_keys(self,locale,*,reference=None):
        """Report exact-catalog omissions against a reference locale."""
        reference=self.fallback if reference is None else reference
        expected=self.catalog(reference)
        actual=self.catalog(locale)
        return sorted(expected.keys()-actual.keys())

    def forget(self,locale):
        """Invalidate only the selected cached locale."""
        locale=self._locale(locale)
        with self._lock:
            return self._cache.pop(locale,None) is not None

    def has(self,key,*,locale=None,fallback=True):
        if type(fallback) is not bool:raise ValueError("Expected boolean fallback")
        locale=self._locale(locale or self.fallback)
        candidates=dict.fromkeys((locale,locale.split("-")[0],self.fallback)) if fallback else (locale,)
        return any(key in self.catalog(language) for language in candidates)

    def source_locale(self,key,*,locale=None):
        """Return the catalog supplying a key, or None when unresolved."""
        locale=self._locale(locale or self.fallback)
        return next((language for language in dict.fromkeys((locale,locale.split("-")[0],self.fallback)) if key in self.catalog(language)),None)

    def get(self, key, *, locale=None, **parameters):
        locale = self._locale(locale or self.fallback)
        candidates = dict.fromkeys((locale, locale.split('-')[0], self.fallback))
        message = next((catalog[key] for language in candidates if key in (catalog := self.catalog(language))), key)
        return _PARAMETER.sub(lambda match: str(parameters.get(match.group(1), match.group(0))), message)

    def effective_catalog(self,locale=None):
        """Return a merged independent snapshot using normal fallback order."""
        language=self._locale(self.fallback if locale is None else locale)
        candidates=tuple(dict.fromkeys((language,language.split("-")[0],self.fallback)))
        with self._lock:
            result={}
            for name in reversed(candidates):result.update(self.catalog(name))
            return result

    def get_strict(self,key,*,locale=None,**parameters):
        """Require an existing translation and every declared placeholder."""
        with self._lock:
            language=self.source_locale(key,locale=locale)
            if language is None:raise KeyError(key)
            message=self.catalog(language)[key]
            missing=set(_PARAMETER.findall(message))-parameters.keys()
            if missing:raise ValueError("Missing translation parameters: "+", ".join(sorted(missing)))
            return _PARAMETER.sub(lambda match:str(parameters[match.group(1)]),message)

    def get_exact(self,key,*,locale=None,**parameters):
        """Resolve only the specified catalog; return the key when absent."""
        language=self._locale(self.fallback if locale is None else locale)
        message=self.catalog(language).get(key,key)
        return _PARAMETER.sub(lambda match:str(parameters.get(match.group(1),match.group(0))),message)

    def get_many(self,keys,*,locale=None,**parameters):
        """Resolve a bounded set of translation keys in caller order."""
        if not isinstance(keys,(list,tuple)) or len(keys)>256 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid translation keys")
        with self._lock:
            return {key:self.get(key,locale=locale,**parameters) for key in keys}

    def _selected_keys(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>256 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid translation selection")
        return tuple(keys)

    def has_many(self,keys,*,locale=None,fallback=True):
        keys=self._selected_keys(keys)
        if type(fallback) is not bool:raise ValueError("Invalid fallback policy")
        with self._lock:return {key:self.has(key,locale=locale,fallback=fallback) for key in keys}

    def source_locales(self,keys,*,locale=None):
        with self._lock:return {key:self.source_locale(key,locale=locale) for key in self._selected_keys(keys)}

    def get_many_exact(self,keys,*,locale=None,**parameters):
        with self._lock:return {key:self.get_exact(key,locale=locale,**parameters) for key in self._selected_keys(keys)}

    def get_many_strict(self,keys,*,locale=None,**parameters):
        with self._lock:return {key:self.get_strict(key,locale=locale,**parameters) for key in self._selected_keys(keys)}

    def plural_categories(self,key,*,locale=None):
        if not isinstance(key,str) or not key:raise ValueError("Invalid plural key")
        language=self._locale(self.fallback if locale is None else locale)
        with self._lock:
            for candidate in dict.fromkeys((language,language.split("-")[0],self.fallback)):
                catalog=self.catalog(candidate)
                categories=tuple(c for c in ("zero","one","two","few","many","other") if f"{key}.{c}" in catalog)
                if categories:return categories
            return ()

    def _selected_locales(self,locales):
        if not isinstance(locales,(list,tuple)) or len(locales)>64:raise ValueError("Invalid locale selection")
        names=tuple(self._locale(locale) for locale in locales)
        if len(set(names))!=len(names):raise ValueError("Duplicate locale selection")
        return names

    def is_cached(self,locale):
        with self._lock:return self._locale(locale) in self._cache

    def preload(self,locales):
        names=self._selected_locales(locales)
        with self._lock:
            previous=dict(self._cache)
            try:return {name:len(self.catalog(name)) for name in names}
            except Exception:
                self._cache.clear()
                self._cache.update(previous)
                raise

    def forget_many(self,locales):
        names=self._selected_locales(locales)
        with self._lock:return sum(self._cache.pop(name,None) is not None for name in names)

    def catalog_counts(self,locales):
        names=self._selected_locales(locales)
        with self._lock:return {name:len(self.catalog(name)) for name in names}

    def has_locale(self,locale):
        name=self._locale(locale)
        path=(self.directory/(name+".json")).resolve()
        return path.parent==self.directory and path.is_file()

    def missing_many(self,keys,*,locale=None,fallback=True):
        return [key for key,exists in self.has_many(keys,locale=locale,fallback=fallback).items() if not exists]

    def present_many(self,keys,*,locale=None,fallback=True):
        return [key for key,exists in self.has_many(keys,locale=locale,fallback=fallback).items() if exists]

    def parameters_many(self,keys,*,locale=None):
        with self._lock:return {key:self.parameters(key,locale=locale) for key in self._selected_keys(keys)}

    def fallback_keys(self,keys,*,locale=None):
        language=self._locale(self.fallback if locale is None else locale)
        return [key for key,source in self.source_locales(keys,locale=language).items() if source is not None and source!=language]

    def shared_keys(self,locales):
        names=self._selected_locales(locales)
        if not names:return []
        with self._lock:
            catalogs=[set(self.catalog(name)) for name in names]
            return sorted(set.intersection(*catalogs))

    def audit(self,locales,*,reference=None,require_no_extra=False):
        """Check exact translation keys and placeholder parity under one lock."""
        names=self._selected_locales(locales)
        reference=self._locale(self.fallback if reference is None else reference)
        if type(require_no_extra) is not bool:raise ValueError("Invalid audit policy")
        with self._lock:
            result={}
            for name in names:
                coverage=self.coverage(name,reference=reference)
                mismatches=self.parameter_mismatches(name,reference=reference)
                result[name]={**coverage,"parameter_mismatches":mismatches,
                    "complete":not coverage["missing"] and not mismatches and (not require_no_extra or not coverage["extra"])}
            return result

    def fallback_chain(self, locale=None):
        language = self._locale(self.fallback if locale is None else locale)
        return tuple(dict.fromkeys((language, language.split("-")[0], self.fallback)))

    def coverage_ratio(self, locale, *, reference=None):
        report = self.coverage(locale, reference=reference)
        return report["translated"] / report["expected"] if report["expected"] else 1.0

    def unchanged_keys(self, locale, *, reference=None):
        reference = self.fallback if reference is None else reference
        with self._lock:
            a, b = self.catalog(reference), self.catalog(locale)
            return tuple(sorted(k for k in a.keys() & b.keys() if a[k] == b[k]))

    def changed_keys(self, locale, *, reference=None):
        reference = self.fallback if reference is None else reference
        with self._lock:
            a, b = self.catalog(reference), self.catalog(locale)
            return tuple(sorted(k for k in a.keys() & b.keys() if a[k] != b[k]))

    def empty_keys(self, locale):
        return tuple(sorted(k for k, v in self.catalog(locale).items() if not v.strip()))

    def union_keys(self, locales):
        names = self._selected_locales(locales)
        with self._lock:
            return tuple(sorted({key for locale in names for key in self.catalog(locale)}))

    def key_locales(self, key, locales):
        if not isinstance(key, str) or not key:
            raise ValueError("Invalid translation key")
        with self._lock:
            return tuple(name for name in self._selected_locales(locales) if key in self.catalog(name))

    def catalog_digest(self, locale):
        import hashlib
        data = json.dumps(dict(self.catalog(locale)), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(data.encode("utf-8")).hexdigest()

    def key_usage_report(self, keys, *, locale=None):
        keys = self._selected_keys(keys)
        language = self._locale(self.fallback if locale is None else locale)
        with self._lock:
            return {key: {"source": (source := self.source_locale(key, locale=language)), "fallback": source is not None and source != language, "missing": source is None} for key in keys}

    def get_with_parameters(self, entries, *, locale=None):
        from collections.abc import Mapping
        if not isinstance(entries, Mapping) or len(entries) > 256 or any(not isinstance(k, str) or not k or not isinstance(v, Mapping) or "locale" in v or "key" in v or any(not isinstance(p, str) for p in v) for k, v in entries.items()):
            raise ValueError("Invalid translation entries")
        with self._lock:
            return {key: self.get(key, locale=locale, **params) for key, params in entries.items()}


    def choice(self, key, count, *, locale=None, rule=None, **parameters):
        """Resolve flat catalog plural keys using a locale-aware category rule.

        A custom rule receives (Decimal count, normalized locale) and returns
        a CLDR category name. The default deliberately supports English only.
        """
        if isinstance(count, bool) or not isinstance(count, (int, float, Decimal)):
            raise TypeError('Expected a numeric count')
        number = Decimal(str(count))
        if not number.is_finite():
            raise ValueError('Expected a finite count')
        locale = self._locale(locale or self.fallback)
        candidates = dict.fromkeys((locale, locale.split('-')[0], self.fallback))
        categories = {'zero', 'one', 'two', 'few', 'many', 'other'}
        parameters['count'] = count
        for language in candidates:
            catalog = self.catalog(language)
            if not any(f'{key}.{category}' in catalog for category in categories):
                continue
            if rule is None:
                if language.split('-')[0] != 'en':
                    raise ValueError('Provide a plural rule for non-English catalogs')
                category = 'one' if abs(number) == 1 and number.as_tuple().exponent >= 0 else 'other'
            else:
                category = rule(number, language)
            if category not in categories:
                raise ValueError('Invalid plural category')
            message = catalog.get(f'{key}.{category}', catalog.get(f'{key}.other'))
            if message is None:
                raise ValueError('Plural catalog requires the selected category or other')
            return _PARAMETER.sub(
                lambda match: str(parameters.get(match.group(1), match.group(0))),
                message,
            )
        return self.get(key, locale=locale, **parameters)

from contextvars import ContextVar
from contextlib import contextmanager

class LocaleContext:
    """Explicit per-context locale selection, isolated across async requests."""
    def __init__(self, translator, *, default=None):
        if not isinstance(translator,Translator):
            raise TypeError('Expected Translator')
        self.translator=translator
        self.default=translator._locale(default or translator.fallback)
        self._current=ContextVar('pyweb_locale',default=self.default)

    def current(self):
        return self._current.get()

    def set(self,locale):
        return self._current.set(self.translator._locale(locale))

    def reset(self,token):
        self._current.reset(token)

    @contextmanager
    def using(self,locale):
        token=self.set(locale)
        try:
            yield self
        finally:
            self.reset(token)

    def get(self,key,**parameters):
        return self.translator.get(key,locale=self.current(),**parameters)

    def exact(self,key,**parameters):
        return self.translator.get_exact(key,locale=self.current(),**parameters)

    def strict(self,key,**parameters):
        return self.translator.get_strict(key,locale=self.current(),**parameters)

    def has(self,key,*,fallback=True):
        return self.translator.has(key,locale=self.current(),fallback=fallback)

    def choice(self,key,count,**parameters):
        return self.translator.choice(key,count,locale=self.current(),**parameters)

    def source(self,key):
        return self.translator.source_locale(key,locale=self.current())

    def keys(self,*,prefix=None):
        return self.translator.keys(self.current(),prefix=prefix)

    def catalog(self):
        return self.translator.effective_catalog(self.current())

    def get_many(self,keys,**parameters):
        return self.translator.get_many(keys,locale=self.current(),**parameters)

    def get_many_exact(self,keys,**parameters):
        return self.translator.get_many_exact(keys,locale=self.current(),**parameters)

    def get_many_strict(self,keys,**parameters):
        return self.translator.get_many_strict(keys,locale=self.current(),**parameters)

    def has_many(self,keys,*,fallback=True):
        return self.translator.has_many(keys,locale=self.current(),fallback=fallback)

    def source_locales(self,keys):
        return self.translator.source_locales(keys,locale=self.current())

    def parameters(self,key):
        return self.translator.parameters(key,locale=self.current())

    def missing_many(self,keys,*,fallback=True):
        return self.translator.missing_many(keys,locale=self.current(),fallback=fallback)

    def present_many(self,keys,*,fallback=True):
        return self.translator.present_many(keys,locale=self.current(),fallback=fallback)


    def using_default(self):
        return self.using(self.default)

    def run_in(self,locale,callback,*args,**kwargs):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        with self.using(locale):
            return sync_call(callback,*args,**kwargs)

    async def run_async_in(self,locale,callback,*args,**kwargs):
        from inspect import iscoroutinefunction
        if not iscoroutinefunction(callback):
            raise TypeError("Expected async callback")
        with self.using(locale):
            return await callback(*args,**kwargs)

    def is_current(self,locale):
        return self.current()==self.translator._locale(locale)

    def is_default(self):
        return self.current()==self.default

    def fork(self,*,default=None):
        return LocaleContext(self.translator,default=self.current() if default is None else default)

    def raw_catalog(self):
        return self.translator.catalog(self.current())

    def has_current_catalog(self):
        return self.translator.has_locale(self.current())

    def require_keys(self,keys,*,fallback=True):
        missing=self.missing_many(keys,fallback=fallback)
        if missing:
            raise LookupError("Missing translation keys")
        return self

    def render_entries(self,entries):
        return self.translator.get_with_parameters(entries,locale=self.current())


def locale_release_contract(locales,reference,*,allow_extra=False):
    if not isinstance(locales,(tuple,list)) or not 1<=len(locales)<=64 or type(allow_extra) is not bool:raise ValueError("Invalid locale contract")
    names=tuple(Translator._locale(v) for v in locales)
    if len(set(names))!=len(names):raise ValueError("Duplicate locale")
    return {"locales":names,"reference":Translator._locale(reference),"allow_extra":allow_extra}

def locale_release_report(translator,contract):
    contract=locale_release_contract(**contract);result={}
    with translator._lock:
        for locale in contract["locales"]:
            coverage=translator.coverage(locale,reference=contract["reference"])
            mismatch=translator.parameter_mismatches(locale,reference=contract["reference"])
            result[locale]={"missing":tuple(coverage["missing"]),"extra":tuple(coverage["extra"]),"parameter_mismatches":mismatch,"ready":not (coverage["missing"] or mismatch or coverage["extra"] and not contract["allow_extra"])}
    return result

def locale_release_require(translator,contract):
    report=locale_release_report(translator,contract)
    if any(not v["ready"] for v in report.values()):raise RuntimeError("Translation release blocked")
    return report

def locale_release_reload(translator,contract):
    contract=locale_release_contract(**contract)
    with translator._lock:
        previous=dict(translator._cache)
        try:
            translator.reload_many(list(dict.fromkeys((*contract["locales"],contract["reference"]))))
            return locale_release_require(translator,contract)
        except BaseException:
            translator._cache.clear();translator._cache.update(previous);raise

def locale_release_missing(translator,contract):
    return tuple(k for k,v in locale_release_report(translator,contract).items() if not v["ready"])

def locale_release_summary(translator,contract):
    rows=locale_release_report(translator,contract)
    return {"locales":len(rows),"ready":sum(v["ready"] for v in rows.values()),"missing_keys":sum(len(v["missing"]) for v in rows.values())}

def locale_release_digest(translator,contract):
    import hashlib
    contract=locale_release_contract(**contract)
    with translator._lock:
        payload={k:dict(translator.catalog(k)) for k in dict.fromkeys((*contract["locales"],contract["reference"]))}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def locale_release_render(translator,contract,key,*,locale,parameters=None):
    contract=locale_release_contract(**contract);locale=Translator._locale(locale)
    if locale not in contract["locales"]:raise ValueError("Locale unavailable")
    with translator._lock:
        locale_release_require(translator,contract)
        if key not in translator.catalog(locale):raise KeyError(key)
        return translator.get_strict(key,locale=locale,**(parameters or {}))

def locale_release_gate(translator,contract):
    contract=locale_release_contract(**contract)
    return lambda:not locale_release_missing(translator,contract)

def locale_release_changes(previous,current):
    a,b=(locale_release_contract(**v) for v in (previous,current))
    return {"added":tuple(k for k in b["locales"] if k not in a["locales"]),"removed":tuple(k for k in a["locales"] if k not in b["locales"]),"reference_changed":a["reference"]!=b["reference"],"policy_changed":a["allow_extra"]!=b["allow_extra"]}
