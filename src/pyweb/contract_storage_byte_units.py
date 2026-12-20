def _size(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid bytes")
    return value
def kibibytes(value):
    return _size(value)/1024
def mebibytes(value):
    return _size(value)/1024**2
def gibibytes(value):
    return _size(value)/1024**3
def bytes_from_blocks(count,block_size):
    return _size(_size(count)*_size(block_size))
def required_blocks(size,block_size):
    size,block_size=_size(size),_size(block_size)
    if not block_size:
        raise ValueError("Empty block")
    return (size+block_size-1)//block_size
