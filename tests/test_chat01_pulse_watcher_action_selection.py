import pytest
from pyweb.pulse_watcher_metrics import WatcherMetrics
@pytest.mark.parametrize("options",[{"actions":[]},{"actions":["unknown"]},{"outcome":"unknown"},{"slow_only":1},{"include_series":1}])
def test_invalid_options(options):
    with pytest.raises(ValueError):WatcherMetrics(None).report(**options)
