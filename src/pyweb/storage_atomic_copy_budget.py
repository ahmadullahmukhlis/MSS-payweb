def copy_bounded(storage,source,destination,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    with storage.open_read(source) as stream:
        return storage.put_stream(destination,iter(lambda:stream.read(65536),b""),max_bytes=max_bytes)
