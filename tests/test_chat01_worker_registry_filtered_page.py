import pytest
from pyweb.queue_supervision import WorkerRegistry
@pytest.mark.parametrize("options",[{"state":"unknown"},{"pause_requested":1},{"seen_after":-1}])
def test_invalid_filters(options):
    with pytest.raises(ValueError):WorkerRegistry(None).page(**options)
