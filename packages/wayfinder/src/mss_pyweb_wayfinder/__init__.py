"""Independent Wayfinder distribution backed by the matching core."""
from pyweb.wayfinder import generate_typescript
from pyweb.wayfinder_query import generate
from .export import export_routes
__all__=["generate_typescript","generate","export_routes"]
