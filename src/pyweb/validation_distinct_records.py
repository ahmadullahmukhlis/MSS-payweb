from collections.abc import Mapping
def duplicate_indices(records, field, *, casefold=False):
    seen=set()
    duplicates=[]
    for index,record in enumerate(records):
        if not isinstance(record,Mapping) or field not in record: raise ValueError("Missing field")
        value=record[field]
        if casefold and isinstance(value,str): value=value.casefold()
        try:
            key=(type(value),value)
            if key in seen: duplicates.append(index)
            seen.add(key)
        except TypeError as e: raise ValueError("Unhashable field") from e
    return tuple(duplicates)
