from dataclasses import dataclass

@dataclass(frozen=True)
class CopyResult:
    bytes_written:int
    chunks:int

def copy_stream(source,destination,*,maximum=10485760,chunk_size=65536):
    if type(maximum) is not int or maximum<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:
        raise ValueError("Invalid limits")
    total=chunks=0
    while True:
        data=source.read(min(chunk_size,maximum-total+1))
        if not isinstance(data,bytes): raise TypeError("Expected binary stream")
        if not data: return CopyResult(total,chunks)
        if total+len(data)>maximum: raise ValueError("Copy exceeds limit")
        written=destination.write(data)
        if written!=len(data): raise OSError("Incomplete write")
        total+=written
        chunks+=1
