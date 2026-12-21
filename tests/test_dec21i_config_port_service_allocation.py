from pyweb.config_port_values import port_union, port_spec_contains, port_spec_report, port_service_mapping, port_service_conflicts, require_unique_service_ports, port_assign_services, port_policy_services, port_service_changes, port_service_defaults

def test_port_union():
    assert port_union('80','81-82')==(80,81,82)


def test_port_spec_contains():
    assert port_spec_contains('80-90','82-83')


def test_port_spec_report():
    assert port_spec_report('80,81')['canonical']=='80-81'


def test_port_service_mapping():
    assert port_service_mapping({'http':'80'})=={'http':80}


def test_port_service_conflicts():
    assert port_service_conflicts({'a':80,'b':80})=={80:('a','b')}


def test_require_unique_service_ports():
    assert require_unique_service_ports({'a':80})=={'a':80}


def test_port_assign_services():
    assert port_assign_services(['a','b'],'80-82',used=[80])=={'a':81,'b':82}


def test_port_policy_services():
    assert port_policy_services({'a':80},'80-82')=={'a':80}


def test_port_service_changes():
    assert port_service_changes({'a':80},{'a':81})['changed']=={'a':(80,81)}


def test_port_service_defaults():
    assert port_service_defaults({}, {'http':80})=={'http':80}
