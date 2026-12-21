import pytest

from pyweb.cli_environment_check import issue_summary, issue_codes, environment_status, require_environment, missing_settings, environment_exit_code, environment_public_report, environment_issue_changes, environment_required_presence, environment_json_summary

def test_issue_summary(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert issue_summary(issues)=={'error':1,'warning':1}


def test_issue_codes(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert issue_codes(issues,level='error')==('missing_app_key',)


def test_environment_status(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert not environment_status(tmp_path,environ={})['ready']


def test_require_environment(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert pytest.raises(RuntimeError,require_environment,tmp_path,environ={}) is not None


def test_missing_settings(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert missing_settings(issues)==('APP_KEY',)


def test_environment_exit_code(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert environment_exit_code(issues)==1


def test_environment_public_report(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert environment_public_report(issues)['codes']==('missing_app_key','env_missing')


def test_environment_issue_changes(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert environment_issue_changes(issues,issues[:1])['resolved']==('env_missing',)


def test_environment_required_presence(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert environment_required_presence({'A':'secret'},['A','B'])=={'A':True,'B':False}


def test_environment_json_summary(tmp_path):
    issues=[{'level':'error','code':'missing_app_key'},{'level':'warning','code':'env_missing'}]
    assert 'missing_app_key' in environment_json_summary(tmp_path,environ={})
