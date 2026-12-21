def context_check(scope,current):
    with scope(True):
        assert current()
    return not current()

from pyweb.telemetry_request_sampling import validate_sample_rate, sample_identifier, sampling_paths, sampling_decision, is_sampled, sampling_context, sampling_callback, sample_count, sample_report, configured_sampling

def test_validate_sample_rate():
    assert validate_sample_rate(.5)==.5


def test_sample_identifier():
    assert sample_identifier(b'a',1) and not sample_identifier(b'a',0)


def test_sampling_paths():
    assert sampling_paths(['/a','/a'])==frozenset({'/a'})


def test_sampling_decision():
    assert sampling_decision('/a',b'a',rate=0,always_paths=['/a'])


def test_is_sampled():
    assert not is_sampled()


def test_sampling_context():
    assert context_check(sampling_context,is_sampled)


def test_sampling_callback():
    assert sampling_callback(lambda:1)() is None


def test_sample_count():
    assert sample_count([b'a',b'b'],1)==2


def test_sample_report():
    assert sample_report([b'a'],0)=={'total':1,'sampled':0,'excluded':1}


def test_configured_sampling():
    assert configured_sampling(lambda:None,rate=.5).rate==.5
