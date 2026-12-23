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

    def first_page(self):
        return 1 if self.total else None

    def last_page(self):
        return self.pages or None

    def previous_page(self):
        return self.page-1 if self.has_previous else None

    def next_page(self):
        return self.page+1 if self.has_next else None

    def is_out_of_range(self):
        return self.page>max(1,self.pages)

    def item_count(self):
        start,end=self.bounds()
        return end-start

    def clamped(self):
        return PageWindow(min(self.page,max(1,self.pages)),self.size,self.total)

    def page_for_item(self, position):
        if type(position) is not int or not 1<=position<=self.total:
            raise ValueError('Item position is outside the result set')
        return (position-1)//self.size+1

    def with_size(self, size):
        # Recalculate the page around the first item in the current window.
        candidate=PageWindow(1,size,self.total)
        offset=min(self.offset,max(0,self.total-1))
        return PageWindow(offset//candidate.size+1,candidate.size,self.total)

    def nearby_pages(self, radius=2):
        if type(radius) is not int or not 0<=radius<=100:
            raise ValueError('Invalid page radius')
        if not self.pages: return ()
        center=min(self.page,self.pages)
        return tuple(range(max(1,center-radius),min(self.pages,center+radius)+1))

    def is_first_page(self):
        return self.page == 1

    def is_last_page(self):
        return self.page == max(1,self.pages)

    def has_items(self):
        return self.item_count() > 0

    def remaining_items(self):
        return self.total - self.bounds()[1]

    def preceding_items(self):
        return self.bounds()[0]

    def with_page(self, page):
        return PageWindow(page,self.size,self.total)

    def with_total(self, total):
        return PageWindow(self.page,self.size,total).clamped()

    def next_window(self):
        current = self.clamped()
        return current.with_page(current.page+1) if current.has_next else None

    def previous_window(self):
        current = self.clamped()
        return current.with_page(current.page-1) if current.has_previous else None

    def metadata(self):
        bounds = self.item_range()
        return {'current_page':self.page,'per_page':self.size,'total':self.total,'last_page':self.pages,'from':bounds[0] if bounds else None,'to':bounds[1] if bounds else None,'has_more_pages':self.has_next}

    def contains_item(self, position):
        if type(position) is not int:
            raise ValueError("Expected integer position")
        start, end = self.bounds()
        return start < position <= end

    def item_positions(self):
        start, end = self.bounds()
        return range(start + 1, end + 1)

    def first_window(self):
        return self.with_page(1)

    def last_window(self):
        return self.with_page(max(1, self.pages))

    def jump(self, delta):
        if type(delta) is not int:
            raise ValueError("Expected page delta")
        return self.with_page(max(1, min(self.clamped().page + delta, max(1, self.pages))))

    def window_for_item(self, position):
        return self.with_page(self.page_for_item(position))

    def is_full(self):
        return self.item_count() == self.size

    def remaining_pages(self):
        return max(0, self.pages - self.page)

    def page_links(self, *, radius=2):
        return tuple({"page": p, "current": p == self.page}
                     for p in self.nearby_pages(radius))

    def validate_items(self, items):
        from itertools import islice
        result = tuple(islice(items, self.size + 1))
        if len(result) != self.item_count():
            raise ValueError("Item count does not match pagination window")
        return result

    def page_offsets(self):
        start,stop=self.bounds()
        return range(start,stop)

    def completion_fraction(self):
        return self.bounds()[1]/self.total if self.total else 1.0

    def relative_position(self,position):
        if not self.contains_item(position): raise ValueError("Position outside page")
        return position-self.bounds()[0]-1

    def absolute_position(self,index):
        if type(index) is not int or not 0<=index<self.item_count(): raise ValueError("Index outside page")
        return self.bounds()[0]+index+1

    def pages_between(self,start,end,*,maximum=1000):
        if any(type(v) is not int for v in (start,end,maximum)) or not 1<=start<=end<=self.pages or not 1<=maximum<=10000 or end-start+1>maximum: raise ValueError("Invalid page interval")
        return tuple(self.with_page(p) for p in range(start,end+1))

    def item_interval_pages(self,first,last):
        if type(first) is not int or type(last) is not int or not 1<=first<=last<=self.total: raise ValueError("Invalid item interval")
        return self.page_for_item(first),self.page_for_item(last)

    def window_overlaps(self,other):
        if not isinstance(other,PageWindow) or self.total!=other.total: raise ValueError("Incompatible window")
        a,b=self.bounds();c,d=other.bounds()
        return max(a,c)<min(b,d)

    def window_intersection(self,other):
        if not self.window_overlaps(other): return None
        a,b=self.bounds();c,d=other.bounds()
        return max(a,c)+1,min(b,d)

    def pages_for_size_options(self,sizes):
        if not isinstance(sizes,(tuple,list)) or not 1<=len(sizes)<=100 or len(set(sizes))!=len(sizes): raise ValueError("Invalid size options")
        return {size:self.with_size(size) for size in sizes}

    def slice_items(self,items):
        from itertools import islice
        start,stop=self.bounds()
        return self.validate_items(islice(items,start,stop))