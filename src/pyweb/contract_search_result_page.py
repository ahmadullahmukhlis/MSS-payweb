def _page(total,number,size):
    if any(type(v) is not int for v in (total,number,size)) or not 0<=total<2**63 or number<1 or not 1<=size<=1000:
        raise ValueError("Invalid page")
    return total,number,size

def page_count(total,size):
    _page(total,1,size)
    return (total+size-1)//size

def page_has_next(total,number,size):
    _page(total,number,size)
    return number<page_count(total,size)

def page_has_previous(total,number,size):
    _page(total,number,size)
    return 1<number<=page_count(total,size)+1

def page_item_count(total,number,size):
    _page(total,number,size)
    return min(size,max(0,total-(number-1)*size))

def page_item_span(total,number,size):
    count=page_item_count(total,number,size)
    return ((number-1)*size+1,(number-1)*size+count) if count else None
