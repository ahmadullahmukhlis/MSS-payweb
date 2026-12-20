from dataclasses import dataclass

@dataclass(frozen=True)
class PageWindow:
    page: int
    size: int
    total: int
    def __post_init__(self):
        if any(type(v) is not int for v in (self.page,self.size,self.total)) or self.page<1 or not 1<=self.size<=1000 or self.total<0:
            raise ValueError('Invalid pagination')
    @property
    def offset(self): return (self.page-1)*self.size
    @property
    def pages(self): return (self.total+self.size-1)//self.size
    @property
    def has_next(self): return self.page<self.pages
    @property
    def has_previous(self): return self.page>1
    def bounds(self): return min(self.offset,self.total), min(self.offset+self.size,self.total)

    def item_range(self):
        """Return one-based inclusive item numbers, or None for an empty page."""
        start, end = self.bounds()
        return (start + 1, end) if start < end else None
