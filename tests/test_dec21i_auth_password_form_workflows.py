from pyweb.auth_password_confirmation_pair import password_pair_from_form, password_pair_matches, password_form_errors, password_form_without_secrets, password_pair_hash, password_change_form, password_pair_rule, password_reset_apply, password_change_apply, password_confirmation_dependency

def test_password_pair_from_form():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_pair_from_form(form)==password


def test_password_pair_matches():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert not password_pair_matches(password,'different')


def test_password_form_errors():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_form_errors(form)=={}


def test_password_form_without_secrets():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_form_without_secrets(form)=={'email':'a@example.test'}


def test_password_pair_hash():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_pair_hash(form,lambda v:'encoded')=='encoded'


def test_password_change_form():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_change_form({**form,'current_password':'old'},lambda v:v=='old')==password


def test_password_pair_rule():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_pair_rule()(form)


def test_password_reset_apply():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_reset_apply({**form,'token':'t'},lambda t,h:t=='t',lambda v:'encoded')


def test_password_change_apply():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_change_apply({**form,'current_password':'old'},lambda v:True,lambda v:'encoded',lambda h:True)


def test_password_confirmation_dependency():
    password='a sufficiently long phrase';form={'password':password,'password_confirmation':password,'email':'a@example.test'}
    assert password_confirmation_dependency()(form)==password
