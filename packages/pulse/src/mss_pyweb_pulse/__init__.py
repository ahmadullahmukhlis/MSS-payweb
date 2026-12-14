"""Public companion interface backed by the matching core framework."""
from pyweb.pulse import Pulse
from pyweb.pulse_series import series, pulse_router
__all__ = ["Pulse","series","pulse_router"]
