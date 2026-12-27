"""Line-oriented interactive console prompts for trusted CLI applications."""
import getpass
import re
import sys
import warnings
from .orm_tools import sync_call
from collections.abc import Mapping

_MISSING = object()


class PromptCancelled(RuntimeError):
    pass


class PromptUnavailable(RuntimeError):
    pass


def _label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('Invalid prompt label')
    return value


class Prompts:
    def __init__(self, *, input_stream=None, output_stream=None, interactive=None, attempts=5, secret_reader=None):
        self.input = sys.stdin if input_stream is None else input_stream
        self.output = sys.stderr if output_stream is None else output_stream
        self.interactive = bool(self.input.isatty()) if interactive is None else interactive
        if type(self.interactive) is not bool or type(attempts) is not int or not 1 <= attempts <= 20:
            raise ValueError('Invalid prompt options')
        self.attempts = attempts
        if secret_reader is not None and not callable(secret_reader):
            raise TypeError('Expected secret reader')
        self.secret_reader = secret_reader

    def _write(self, text):
        self.output.write(text)
        self.output.flush()

    def _read(self, label):
        self._write(label)
        try:
            value = self.input.readline(4097)
        except KeyboardInterrupt:
            raise PromptCancelled('Prompt cancelled') from None
        if not isinstance(value,str):
            raise PromptCancelled('Expected text input')
        if value == '':
            raise PromptCancelled('Input ended')
        if len(value.rstrip('\r\n')) > 4096 or (len(value) == 4097 and not value.endswith('\n')):
            raise PromptCancelled('Input too long')
        return value.rstrip('\r\n')

    def _ask(self, label, parse, default=_MISSING):
        _label(label)
        if default is not _MISSING:
            default_value = parse(default)
        if not self.interactive:
            if default is _MISSING:
                raise PromptUnavailable('Interactive input required')
            return default_value
        for _ in range(self.attempts):
            raw = self._read(label + (' [Enter for default]' if default is not _MISSING else '') + ': ')
            if raw == '' and default is not _MISSING:
                return default_value
            try:
                return parse(raw)
            except ValueError:
                self._write('Invalid input. Try again.\n')
        raise PromptCancelled('Too many invalid attempts')

    def text(self, label, *, default=_MISSING, required=True, validate=None):
        if type(required) is not bool or (validate is not None and not callable(validate)):
            raise ValueError('Invalid text options')
        def parse(value):
            if not isinstance(value, str) or len(value) > 4096 or (required and not value.strip()) or (validate is not None and not sync_call(validate,value)):
                raise ValueError('Invalid text')
            return value
        return self._ask(label, parse, default)

    def confirm(self, label, *, default=_MISSING):
        def parse(value):
            if type(value) is bool:
                return value
            if isinstance(value, str) and value.strip().lower() in ('y', 'yes', 'n', 'no'):
                return value.strip().lower() in ('y', 'yes')
            raise ValueError('Expected yes or no')
        _label(label)
        return self._ask(label + ' (yes/no)', parse, default)

    def _options(self, options):
        if not isinstance(options, Mapping) or not 1 <= len(options) <= 100:
            raise ValueError('Expected 1 to 100 named options')
        items = list(options.items())
        for key, label in items:
            if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', key):
                raise ValueError('Invalid option key')
            _label(label)
        if self.interactive:
            for index, (_, label) in enumerate(items, 1):
                self._write(f'{index}. {label}\n')
        return [key for key, _ in items]

    @staticmethod
    def _choice(raw, keys):
        if not isinstance(raw, str) or not re.fullmatch(r'[0-9]{1,3}', raw.strip()) or not 1 <= int(raw) <= len(keys):
            raise ValueError('Invalid choice')
        return keys[int(raw)-1]

    def select(self, label, options, *, default=_MISSING):
        keys = self._options(options)
        if default is not _MISSING:
            if default not in keys: raise ValueError('Invalid default option')
            default = str(keys.index(default)+1)
        return self._ask(label + ' (number)', lambda raw: self._choice(raw, keys), default)

    def multiselect(self, label, options, *, default=_MISSING, minimum=1, maximum=None):
        keys = self._options(options)
        maximum = len(keys) if maximum is None else maximum
        if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= len(keys):
            raise ValueError('Invalid selection limits')
        def parse(raw):
            values = [] if raw == '' else [self._choice(part, keys) for part in raw.split(',')]
            if len(set(values)) != len(values) or not minimum <= len(values) <= maximum:
                raise ValueError('Invalid selection')
            return values
        if default is not _MISSING:
            if not isinstance(default, (tuple, list)) or any(key not in keys for key in default):
                raise ValueError('Invalid default selection')
            default = ','.join(str(keys.index(key)+1) for key in default)
        return self._ask(label + ' (comma-separated numbers)', parse, default)

    def search(self,label,options,*,default=_MISSING,case_sensitive=False,max_results=20):
        """Search a fixed, bounded option inventory without shell or network access."""
        _label(label)
        if type(case_sensitive) is not bool or type(max_results) is not int or not 1<=max_results<=100:
            raise ValueError("Invalid search options")
        if not isinstance(options,Mapping) or not 1<=len(options)<=100:
            raise ValueError("Expected named options")
        snapshot=dict(options)
        for key,value in snapshot.items():
            if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",key):
                raise ValueError("Invalid option key")
            _label(value)
        if default is not _MISSING and (not isinstance(default,str) or default not in snapshot):
            raise ValueError("Invalid default option")
        if not self.interactive:
            if default is _MISSING:raise PromptUnavailable("Interactive input required")
            return default
        def normalized(value):
            return value if case_sensitive else value.casefold()
        for _ in range(self.attempts):
            query=self._read(label+" (search): ")
            if query=="" and default is not _MISSING:return default
            needle=normalized(query.strip())
            matches=[key for key,value in snapshot.items()
                if needle in normalized(key) or needle in normalized(value)]
            if not matches:
                self._write("No matching options. Try again.\\n".replace("\\n","\n"))
                continue
            if len(matches)>max_results:
                self._write("Too many matches. Refine the search.\\n".replace("\\n","\n"))
                continue
            for index,key in enumerate(matches,1):
                self._write(f"{index}. {snapshot[key]}\n")
            try:return self._choice(self._read("Select number: "),matches)
            except ValueError:self._write("Invalid input. Try again.\n")
        raise PromptCancelled("Too many invalid attempts")

    def confirmed_password(self,label,*,minimum=8,confirmation_label="Confirm password"):
        import hmac
        _label(label);_label(confirmation_label)
        for _ in range(self.attempts):
            value=self.password(label,minimum=minimum)
            confirmation=self.password(confirmation_label,minimum=minimum)
            if hmac.compare_digest(value.encode("utf-8"),confirmation.encode("utf-8")):return value
            self._write("Passwords do not match. Try again.\n")
        raise PromptCancelled("Too many mismatched passwords")

    def password(self, label, *, minimum=8):
        _label(label)
        if type(minimum) is not int or not 1 <= minimum <= 4096:
            raise ValueError('Invalid minimum password length')
        if not self.interactive:
            raise PromptUnavailable('Secure interactive input required')
        reader = self.secret_reader or getpass.getpass
        for _ in range(self.attempts):
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('error', getpass.GetPassWarning)
                    value = sync_call(reader,label + ': ', stream=self.output)
            except getpass.GetPassWarning:
                raise PromptUnavailable('Non-echoing password input unavailable') from None
            except (EOFError, KeyboardInterrupt):
                raise PromptCancelled('Prompt cancelled') from None
            if isinstance(value, str) and minimum <= len(value) <= 4096:
                return value
            self._write('Invalid password length. Try again.\n')
        raise PromptCancelled('Too many invalid attempts')


    def integer(self, label, *, minimum=None, maximum=None, default=_MISSING):
        if any(v is not None and type(v) is not int for v in (minimum,maximum)) or (minimum is not None and maximum is not None and minimum>maximum): raise ValueError('Invalid integer bounds')
        def parse(value):
            if type(value) is int: result=value
            elif isinstance(value,str) and re.fullmatch(r'[+-]?[0-9]{1,100}',value.strip()): result=int(value)
            else: raise ValueError('Expected integer')
            if minimum is not None and result<minimum or maximum is not None and result>maximum: raise ValueError('Integer out of range')
            return result
        return self._ask(label,parse,default)

    def decimal(self, label, *, default=_MISSING):
        from decimal import Decimal, InvalidOperation
        def parse(value):
            if not isinstance(value,(str,Decimal,int)) or isinstance(value,bool): raise ValueError('Expected decimal')
            try: result=Decimal(value)
            except InvalidOperation: raise ValueError('Invalid decimal') from None
            if not result.is_finite(): raise ValueError('Expected finite decimal')
            return result
        return self._ask(label,parse,default)

    def date(self, label, *, default=_MISSING):
        from datetime import date
        def parse(value):
            if type(value) is date: return value
            if not isinstance(value,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',value): raise ValueError('Expected YYYY-MM-DD')
            return date.fromisoformat(value)
        return self._ask(label,parse,default)

    def time(self, label, *, default=_MISSING):
        from datetime import time
        def parse(value):
            if type(value) is time and value.tzinfo is None: return value
            if not isinstance(value,str) or not re.fullmatch(r'[0-9]{2}:[0-9]{2}',value): raise ValueError('Expected HH:MM')
            return time.fromisoformat(value)
        return self._ask(label,parse,default)

    def email(self, label, *, default=_MISSING):
        def parse(value):
            if not isinstance(value,str) or len(value)>254 or not re.fullmatch(r'[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+',value): raise ValueError('Expected email syntax')
            return value
        return self._ask(label,parse,default)

    def port(self, label, *, default=_MISSING):
        return self.integer(label,minimum=1,maximum=65535,default=default)

    def url(self, label, *, default=_MISSING):
        from urllib.parse import urlsplit
        def parse(value):
            if not isinstance(value,str) or any(c.isspace() or ord(c)<32 or c==chr(92) for c in value): raise ValueError('Invalid URL')
            parts=urlsplit(value)
            if parts.scheme not in ('http','https') or not parts.hostname or parts.username is not None or parts.password is not None or (parts.port is not None and not 1<=parts.port<=65535): raise ValueError('Invalid HTTP URL')
            return value
        return self._ask(label,parse,default)

    def ip_address(self, label, *, default=_MISSING):
        from ipaddress import ip_address
        def parse(value):
            if not isinstance(value,str): raise ValueError('Expected IP address')
            return str(ip_address(value))
        return self._ask(label,parse,default)

    def uuid(self, label, *, default=_MISSING):
        from uuid import UUID
        def parse(value):
            if isinstance(value,UUID): return value
            if not isinstance(value,str): raise ValueError('Expected UUID')
            return UUID(value)
        return self._ask(label,parse,default)

    def timezone(self, label, *, default=_MISSING):
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        def parse(value):
            if not isinstance(value,str): raise ValueError('Expected timezone name')
            try: return ZoneInfo(value).key
            except (ZoneInfoNotFoundError,ValueError): raise ValueError('Unknown timezone') from None
        return self._ask(label,parse,default)

def project_wizard(prompts, create, frontends):
    name = prompts.text('Project name', validate=lambda value: re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', value) is not None)
    frontend = prompts.select('Frontend', {kind: kind for kind in frontends}, default='html')
    if not prompts.confirm('Create project', default=False):
        return None
    return create(name, frontend, False)
