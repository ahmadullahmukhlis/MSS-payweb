"""Bounded pagination envelope for already paginated query results."""
from itertools import islice
from urllib.parse import urlsplit
from pyweb.pagination_links import page_count,pagination_meta,navigation_links
from pyweb.resources import Resource

class Page:
    def __init__(self,items,*,total,page=1,per_page=20):
        if type(total) is not int or not 0<=total<2**63 or type(per_page) is not int or not 1<=per_page<=100 or type(page) is not int or not 1<=page<=page_count(total,per_page):
            raise ValueError("Invalid pagination metadata")
        if isinstance(items,(str,bytes,dict)):raise ValueError("Expected page items")
        self._items=tuple(islice(items,per_page+1))
        if len(self._items)>min(per_page,max(0,total-(page-1)*per_page)):
            raise ValueError("Invalid page size")
        self.total,self.page,self.per_page=total,page,per_page

    def response(self,resource,*,url):
        if not isinstance(resource,type) or not issubclass(resource,Resource):raise TypeError("Resource required")
        if not isinstance(url,str) or not url.startswith("/") or url.startswith("//") or any(c.isspace() or ord(c)<32 or ord(c)==127 or c==chr(92) for c in url):
            raise ValueError("Local pagination URL required")
        parts=urlsplit(url)
        from urllib.parse import unquote
        decoded=unquote(parts.path)
        if parts.netloc or parts.scheme or parts.fragment or decoded.startswith("//") or any(ord(c)<32 or ord(c)==127 or c==chr(92) for c in decoded):
            raise ValueError("Local pagination URL required")
        return {"data":[resource.item(item) for item in self._items],"meta":pagination_meta(self.total,self.page,self.per_page),"links":navigation_links(url,self.page,self.total,self.per_page)}
