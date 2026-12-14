import pytest

from pyweb.console import Command, Console


class Demo(Command):
    name = 'demo:run'

    def configure(self, parser):
        parser.add_argument('name')
        parser.add_argument('--fail', action='store_true')

    def handle(self, args):
        if args.fail:
            self.error('Request failed')
            return 3
        self.info('Hello ' + args.name)


def test_fluent_console_assertions():
    console = Console()
    console.register(Demo())
    result = console.capture('demo:run', ['Ada'])
    assert result.assert_success().assert_output('Hello Ada\n', exact=True) is result
    result.assert_output('Ada').assert_missing_output('Request failed').assert_no_output(stderr=True)
    failed = console.capture('demo:run', ['Ada', '--fail'])
    failed.assert_failure().assert_exit_code(3).assert_output('Request failed', stderr=True)
    failed.assert_no_output()
    console.capture('demo:run').assert_exit_code(2).assert_output('required', stderr=True)


def test_assertion_failures_do_not_echo_sensitive_output():
    console = Console()
    console.register(Demo())
    result = console.capture('demo:run', ['secret-value'])
    for check in (lambda: result.assert_failure(),
                  lambda: result.assert_exit_code(7),
                  lambda: result.assert_output('different'),
                  lambda: result.assert_missing_output('secret-value'),
                  lambda: result.assert_no_output()):
        with pytest.raises(AssertionError) as exc:
            check()
        assert 'secret-value' not in str(exc.value)
    with pytest.raises(ValueError):
        result.assert_exit_code(True)
    with pytest.raises(TypeError):
        result.assert_output(5)
