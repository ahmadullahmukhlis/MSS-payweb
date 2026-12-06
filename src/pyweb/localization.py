"""Request-independent, JSON-based translation with explicit locale fallback."""
import json
import re
from pathlib import Path
from threading import RLock
from types import MappingProxyType

_LOCALE = re.compile(r'[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{2,8})*\Z')
_PARAMETER = re.compile(r'(?<![\w:]):([A-Za-z_][A-Za-z0-9_]*)')


class Translator:
    def __init__(self, directory='lang', fallback='en'):
        self.directory = Path(directory).resolve()
        self.fallback = self._locale(fallback)
        self._cache = {}
        self._lock = RLock()

    @staticmethod
    def _locale(locale):
        if not isinstance(locale, str) or not _LOCALE.fullmatch(locale):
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
                    data = json.loads(path.read_text(encoding='utf-8'))
                    if not isinstance(data, dict) or any(not isinstance(v, str) for v in data.values()):
                        raise ValueError('Translation catalog must map keys to strings')
                self._cache[locale] = MappingProxyType(data)
            return self._cache[locale]

    def clear(self):
        with self._lock:
            self._cache.clear()

    def get(self, key, *, locale=None, **parameters):
        locale = self._locale(locale or self.fallback)
        candidates = dict.fromkeys((locale, locale.split('-')[0], self.fallback))
        message = next((catalog[key] for language in candidates if key in (catalog := self.catalog(language))), key)
        return _PARAMETER.sub(lambda match: str(parameters.get(match.group(1), match.group(0))), message)
