
from pyweb.cli_test_summary import test_outcome, test_exit_report, pytest_arguments, pytest_command, run_test_report, require_test_success, test_report_json, test_suite_report, run_test_suites, test_exit_status

def test_test_outcome():
    assert test_outcome(5)=='No tests collected'


def test_test_exit_report():
    assert test_exit_report(0,5)['success']


def test_pytest_arguments():
    assert pytest_arguments(['-q'])==('-q',)


def test_pytest_command():
    assert pytest_command(['-q'])[-1]=='-q'


def test_run_test_report():
    assert run_test_report(['-q'],runner=lambda cmd:0,clock=lambda:1)['duration_ms']==0


def test_require_test_success():
    assert require_test_success(test_exit_report(0,1))['success']


def test_test_report_json():
    assert '"success":true' in test_report_json(test_exit_report(0,1))


def test_test_suite_report():
    assert test_suite_report([test_exit_report(0,2),test_exit_report(1,3)])['failed']==1


def test_run_test_suites():
    assert run_test_suites([['-q'],['-x']],runner=lambda cmd:1,clock=lambda:1,fail_fast=True)['skipped']==1


def test_test_exit_status():
    assert test_exit_status([test_exit_report(0,1)])==0
