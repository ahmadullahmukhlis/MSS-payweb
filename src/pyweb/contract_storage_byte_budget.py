def bounded_bytes(chunks, *, max_bytes, max_chunks=10000):
    """Yield byte chunks while enforcing both byte and item budgets."""
    if type(max_bytes) is not int or max_bytes<0 or type(max_chunks) is not int or max_chunks<1:
        raise ValueError("Invalid budget")
    total=0
    for index,chunk in enumerate(chunks):
        if index>=max_chunks or type(chunk) is not bytes:
            raise ValueError("Invalid chunk or chunk budget exceeded")
        total+=len(chunk)
        if total>max_bytes:
            raise ValueError("Byte budget exceeded")
        yield chunk
