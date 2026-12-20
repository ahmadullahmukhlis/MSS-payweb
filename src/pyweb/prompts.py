"""Line-oriented interactive console prompts for trusted CLI applications."""
import getpass
import re
import sys
import warnings
from collections.abc import Mapping

_MISSING = object()


class PromptCancelled(RuntimeError):
    pass


class PromptUnavailable(RuntimeError):
    pass


def _label(value):
    if not isinstance(value, str) or not value or len(value) > 200 or any(ord(c) < 32 or ord(c) == 127 for c in value):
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
            if not isinstance(value, str) or len(value) > 4096 or (required and not value.strip()) or (validate is not None and not validate(value)):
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
                    value = reader(label + ': ', stream=self.output)
            except getpass.GetPassWarning:
                raise PromptUnavailable('Non-echoing password input unavailable') from None
            except (EOFError, KeyboardInterrupt):
                raise PromptCancelled('Prompt cancelled') from None
            if isinstance(value, str) and minimum <= len(value) <= 4096:
                return value
            self._write('Invalid password length. Try again.\n')
        raise PromptCancelled('Too many invalid attempts')


def project_wizard(prompts, create, frontends):
    name = prompts.text('Project name', validate=lambda value: re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', value) is not None)
    frontend = prompts.select('Frontend', {kind: kind for kind in frontends}, default='html')
    if not prompts.confirm('Create project', default=False):
        return None
    return create(name, frontend, False)
