"""Breeze browser starter using existing PyWeb authentication APIs."""
from pyweb.breeze import breeze_router
from pyweb.breeze_recovery import recovery_router
from .starter import starter_router
__all__=["breeze_router","recovery_router","starter_router"]
