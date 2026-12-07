import getpass
import io
import warnings
import pytest
from pyweb.prompts import Prompts,PromptCancelled,PromptUnavailable,project_wizard
from pyweb.scaffold import FRONTENDS,new_project


def make(data='',**kwargs):
    output=io.StringIO()
    return Prompts(input_stream=io.StringIO(data),output_stream=output,interactive=True,**kwargs),output


def test_text_validation_and_default():
    p,out=make('invalid\nvalid\n\n')
    assert p.text('Name',validate=lambda value:value=='valid')=='valid'
    assert 'Invalid input' in out.getvalue()
    assert p.text('Name',default='default')=='default'


def test_confirm_select_and_multiple():
    p,_=make('maybe\nyes\n3\n2\n1,1\n2,1\n')
    assert p.confirm('Continue') is True
    options={'a':'Alpha','b':'Beta'}
    assert p.select('Select',options)=='b'
    assert p.multiselect('Select many',options)==['b','a']


def test_noninteractive_requires_explicit_defaults():
    p=Prompts(input_stream=io.StringIO('unread'),output_stream=io.StringIO(),interactive=False)
    assert p.confirm('Continue',default=False) is False
    assert p.select('Choice',{'a':'Alpha'},default='a')=='a'
    assert p.multiselect('Choices',{'a':'Alpha'},minimum=0,default=[])==[]
    with pytest.raises(PromptUnavailable):p.text('Name')
    with pytest.raises(PromptUnavailable):p.password('Password')
    assert p.input.tell()==0


def test_cancellation_and_attempt_limit():
    p,_=make('')
    with pytest.raises(PromptCancelled):p.text('Name')
    p,_=make('wrong\nwrong\n',attempts=2)
    with pytest.raises(PromptCancelled):p.confirm('Continue')


def test_password_is_not_printed_and_no_echo_fallback():
    secrets=iter(['x','valid-password'])
    p,out=make(secret_reader=lambda label,stream:next(secrets))
    assert p.password('Password')=='valid-password'
    assert 'valid-password' not in out.getvalue()
    def unavailable(label,stream):warnings.warn('No TTY',getpass.GetPassWarning)
    p,_=make(secret_reader=unavailable)
    with pytest.raises(PromptUnavailable):p.password('Password')


def test_wizard_creates_real_project_or_declines(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    p,_=make('bad name\ndemo\n\nyes\n')
    root=project_wizard(p,new_project,FRONTENDS)
    assert root.name=='demo' and (root/'main.py').is_file() and (root/'.env').stat().st_mode&0o777==0o600
    p,_=make('declined\n\n\n')
    assert project_wizard(p,new_project,FRONTENDS) is None
    assert not (tmp_path/'declined').exists()


def test_interactive_cli_command(tmp_path,monkeypatch):
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    p,_=make('cli_demo\n\nyes\n')
    monkeypatch.setattr('pyweb.prompts.Prompts',lambda:p)
    assert main(['new:interactive'])==0
    assert (tmp_path/'cli_demo'/'main.py').is_file()
    p,_=make('')
    monkeypatch.setattr('pyweb.prompts.Prompts',lambda:p)
    assert main(['new:interactive'])==130
