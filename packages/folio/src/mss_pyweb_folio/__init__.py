"""Public companion interface backed by the matching core framework."""
from pyweb.page_routes import Page, discover_pages, page_router
from pyweb.folio_policies import policy_page_router
__all__ = ["Page","discover_pages","page_router","policy_page_router"]
