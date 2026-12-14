"""Public companion interface backed by the matching core framework."""
from pyweb.dusk import Browser, browser_session
from pyweb.dusk_interactions import InteractiveBrowser, Scope
from pyweb.dusk_artifacts import capture_failure
__all__ = ["Browser","browser_session","InteractiveBrowser","Scope","capture_failure"]
