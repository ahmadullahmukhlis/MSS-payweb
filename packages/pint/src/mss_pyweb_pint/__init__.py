"""Public companion interface backed by the matching core framework."""
from pyweb.quality import run_quality
from pyweb.quality_changed import changed, quality_changed
from pyweb.quality_presets import render_preset, install_preset
__all__ = ["run_quality","changed","quality_changed","render_preset","install_preset"]
