from pyweb.security_named_redirect_destinations import RedirectDestinations
from pyweb.security_redirect_origin_policy import RedirectPolicy

from pyweb.security_named_redirect_destinations import redirect_catalog, redirect_allowed_fields, redirect_parameter_schema, redirect_destination_response, redirect_authorized, redirect_catalog_subset, redirect_registry_merge, redirect_registry_changes, redirect_dependency, redirect_catalog_report

def test_redirect_catalog():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_catalog(reg)==('account',)


def test_redirect_allowed_fields():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_allowed_fields(reg,'account')==('ref',)


def test_redirect_parameter_schema():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_parameter_schema(reg,'account',{'ref':'x'},required=['ref'])=={'ref':'x'}


def test_redirect_destination_response():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_destination_response(reg,'account').status_code==303


def test_redirect_authorized():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_authorized(reg,'account',actor=1,authorize=lambda *a:True).status_code==303


def test_redirect_catalog_subset():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_catalog(redirect_catalog_subset(reg,['account'],policy))==('account',)


def test_redirect_registry_merge():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_catalog(redirect_registry_merge(policy,reg))==('account',)


def test_redirect_registry_changes():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_registry_changes(reg,reg)['changed']==()


def test_redirect_dependency():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert callable(redirect_dependency(reg,'account'))


def test_redirect_catalog_report():
    policy=RedirectPolicy(['https://example.test']);reg=RedirectDestinations(policy,{'account':('https://example.test/account',('ref',))})
    assert redirect_catalog_report(reg)=={'account':{'fields':('ref',)}}
