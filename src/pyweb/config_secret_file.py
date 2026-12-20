from pathlib import Path

def read_secret_file(path, *, maximum=65536, encoding="utf-8"):
    if type(maximum) is not int or not 1<=maximum<=1048576:
        raise ValueError("Invalid secret size limit")
    with Path(path).open("rb") as stream:
        data=stream.read(maximum+1)
    if not data or len(data)>maximum:
        raise ValueError("Empty or oversized secret")
    value=data.decode(encoding).removesuffix("\n").removesuffix("\r")
    if not value or "\x00" in value: raise ValueError("Invalid secret")
    return value
