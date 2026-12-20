def copy_bounded(storage,source,destination,*,max_bytes,expected_bytes=None,overwrite=True):
    if type(max_bytes) is not int or max_bytes<0 or type(overwrite) is not bool or (expected_bytes is not None and (type(expected_bytes) is not int or not 0<=expected_bytes<=max_bytes)):raise ValueError("Invalid copy policy")
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    with storage.open_read(source) as stream:
        def chunks():
            count=0
            while chunk:=stream.read(65536):
                if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
                count+=len(chunk)
                if count>max_bytes or (expected_bytes is not None and count>expected_bytes):raise ValueError("Copy exceeds budget")
                yield chunk
            if expected_bytes is not None and count!=expected_bytes:raise ValueError("Copy length mismatch")
        if overwrite:return storage.put_stream(destination,chunks(),max_bytes=max_bytes)
        return storage.put_stream(destination,chunks(),max_bytes=max_bytes,overwrite=False)
