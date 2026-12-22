from dataclasses import dataclass

@dataclass(frozen=True)
class PageWindow:
    total: int
    page: int
    size: int
    def __post_init__(self):
        if any(type(x) is not int for x in (self.total,self.page,self.size)) or self.total<0 or self.page<1 or self.size<1:
            raise ValueError('Invalid pagination')

def page_count(w):
    return (w.total+w.size-1)//w.size


def page_offset(w):
    return (w.page-1)*w.size


def page_limit(w):
    return min(w.size,max(0,w.total-page_offset(w)))


def page_first_item(w):
    return page_offset(w)+1 if page_limit(w) else None


def page_last_item(w):
    return page_offset(w)+page_limit(w) if page_limit(w) else None


def page_has_next(w):
    return w.page<page_count(w)


def page_has_previous(w):
    return w.page>1 and page_count(w)>0


def page_clamp(w):
    return min(w.page,max(1,page_count(w)))


def page_range(w,radius=2):
    if type(radius) is not int or radius<0: raise ValueError('Invalid radius')
    center=page_clamp(w)
    return list(range(max(1,center-radius),min(page_count(w),center+radius)+1))


def page_metadata(w):
    return {'total':w.total,'page':w.page,'size':w.size,'last_page':page_count(w),'from':page_first_item(w),'to':page_last_item(w)}
