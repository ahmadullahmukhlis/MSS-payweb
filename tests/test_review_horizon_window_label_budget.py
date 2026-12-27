import pytest
from pyweb.horizon_alerts import alert_windows

@pytest.mark.parametrize("label", ["x"*201,"bad\nlabel","bad\x7f"])
def test_invalid_window_labels(label):
    with pytest.raises(ValueError):alert_windows({label:{"points":[]}})
