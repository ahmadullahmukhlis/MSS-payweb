from pyweb.config_ip_networks import network_version_groups, network_match, network_require_match, network_batch_addresses, network_policy_report, network_is_subset, network_restrict, network_policy_changes, network_subnets, network_policy_callback

def test_network_version_groups():
    assert network_version_groups(['10.0.0.0/8'])[4]==('10.0.0.0/8',)


def test_network_match():
    assert network_match('10.1.2.3',['10.0.0.0/8','10.1.0.0/16'])=='10.1.0.0/16'


def test_network_require_match():
    assert network_require_match('10.1.2.3',['10.0.0.0/8'])=='10.0.0.0/8'


def test_network_batch_addresses():
    assert network_batch_addresses(['10.0.0.1','11.0.0.1'],['10.0.0.0/8'])==(True,False)


def test_network_policy_report():
    assert not network_policy_report('10.0.0.1',allowed=['10.0.0.0/8'],denied=['10.0.0.0/24'])['allowed']


def test_network_is_subset():
    assert network_is_subset(['10.1.0.0/16'],['10.0.0.0/8'])


def test_network_restrict():
    assert network_restrict(['10.1.0.0/16'],['10.0.0.0/8'])==('10.1.0.0/16',)


def test_network_policy_changes():
    assert network_policy_changes([],['10.0.0.0/8'])['added']==('10.0.0.0/8',)


def test_network_subnets():
    assert network_subnets('10.0.0.0/24',25)==('10.0.0.0/25','10.0.0.128/25')


def test_network_policy_callback():
    assert network_policy_callback(['10.0.0.0/8'])('10.0.0.1')
