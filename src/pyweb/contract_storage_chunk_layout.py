def _layout(size,chunk):
    if type(size) is not int or not 0<=size<2**63 or type(chunk) is not int or not 1<=chunk<2**63:
        raise ValueError("Invalid layout")
    return (size+chunk-1)//chunk
def chunk_count(size,chunk):
    return _layout(size,chunk)
def chunk_bounds(size,chunk,index):
    count=_layout(size,chunk)
    if type(index) is not int or not 0<=index<count:
        raise ValueError("Invalid index")
    return index*chunk,min(size,(index+1)*chunk)
def chunk_size(size,chunk,index):
    a,b=chunk_bounds(size,chunk,index)
    return b-a
def chunk_index(size,chunk,offset):
    _layout(size,chunk)
    if type(offset) is not int or not 0<=offset<size:
        raise ValueError("Invalid offset")
    return offset//chunk
def final_chunk_size(size,chunk):
    count=_layout(size,chunk)
    return chunk_size(size,chunk,count-1) if count else 0
