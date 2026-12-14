import pytest
from pyweb.core import Application
from pyweb.deployment_debug_mode_startup_guard import ProductionDebugGuard
def test_debug():
    with pytest.raises(RuntimeError):Application(debug=True,providers=[ProductionDebugGuard()])
