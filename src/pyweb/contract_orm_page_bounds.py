def page_bounds(page, per_page, *, max_offset=1000000):
    """Return offset and limit, rejecting excessive database offsets."""
    if any(type(v) is not int for v in (page,per_page,max_offset)):
        raise ValueError("Expected integers")
    if page<1 or not 1<=per_page<=1000 or max_offset<0:
        raise ValueError("Invalid pagination")
    offset=(page-1)*per_page
    if offset>max_offset:
        raise ValueError("Offset exceeds budget")
    return offset,per_page
