"""Import remote CSV through the existing trusted ServiceHttp transport."""
from dataclasses import dataclass
from types import MappingProxyType

from .csv_records import validate_header
from .csv_import_admission import admit_csv_bytes
from .http_client import _path
from .http_response_stream_budget import collect_chunks
from .orm_tools import sync_call


@dataclass(frozen=True)
class CsvImportPolicy:
    header: tuple
    max_bytes: int = 1048576
    max_rows: int = 1000
    max_cell_bytes: int = 4096
    delimiter: str = ","
    allow_blank: bool = True
    unique_keys: tuple = ()

    def __post_init__(self):
        header = validate_header(self.header)
        object.__setattr__(self, "header", header)
        if type(self.max_bytes) is not int or not 1 <= self.max_bytes <= 10485760:
            raise ValueError("Invalid CSV byte budget")
        if type(self.max_rows) is not int or not 0 <= self.max_rows <= 100000:
            raise ValueError("Invalid CSV row budget")
        if type(self.max_cell_bytes) is not int or not 1 <= self.max_cell_bytes <= self.max_bytes:
            raise ValueError("Invalid CSV cell budget")
        if self.delimiter not in (",", ";", "\t", "|") or type(self.allow_blank) is not bool:
            raise ValueError("Invalid CSV policy")
        if (not isinstance(self.unique_keys, (tuple, list)) or
                any(not isinstance(k, str) or k not in header for k in self.unique_keys)
                or len(set(self.unique_keys)) != len(self.unique_keys)):
            raise ValueError("Invalid CSV unique keys")
        object.__setattr__(self, "unique_keys", tuple(self.unique_keys))


def fetch_csv(service, path, policy, *, params=None, parsers=None, validator=None):
    if not isinstance(policy, CsvImportPolicy):
        raise TypeError("Expected CSV import policy")
    _path(path)
    parsers,validator=csv_import_callbacks(policy,parsers,validator)
    with service.accept_csv().without_retry().stream(
        path, params=params, max_bytes=policy.max_bytes
    ) as (response, chunks):
        if response.status_code != 200:
            response.raise_for_status()
            raise ValueError("Expected complete CSV document")
        types = response.headers.get_list("content-type")
        if len(types) != 1:
            raise ValueError("Expected CSV media type")
        parts = [part.strip().lower() for part in types[0].split(";")]
        if parts[0] != "text/csv" or parts[1:] not in (
            [], ["charset=utf-8"], ['charset="utf-8"']
        ):
            raise ValueError("Expected UTF-8 CSV")
        raw = collect_chunks(chunks, max_bytes=policy.max_bytes)
        validate_csv_length(response.headers.get_list("content-length"),len(raw))
    return parse_csv_import(raw,policy,parsers=parsers,validator=validator)


def csv_import_callbacks(policy,parsers,validator):
    if not isinstance(policy,CsvImportPolicy):raise TypeError('Expected CSV import policy')
    if parsers is None:
        parsers = {}
    if (not isinstance(parsers, dict) or not parsers.keys() <= set(policy.header)
            or any(not callable(p) for p in parsers.values())):
        raise ValueError("Invalid CSV parser mapping")
    parsers = dict(parsers)
    if validator is not None and not callable(validator):
        raise TypeError("Expected row validator")
    return parsers,validator


def parse_csv_import(raw,policy,*,parsers=None,validator=None):
    parsers,validator=csv_import_callbacks(policy,parsers,validator)
    if not isinstance(raw,bytes):raise TypeError('Expected bytes')
    records = admit_csv_bytes(raw, header=policy.header, max_bytes=policy.max_bytes,
                              max_rows=policy.max_rows, max_cell_bytes=policy.max_cell_bytes,
                              delimiter=policy.delimiter, allow_blank=policy.allow_blank)
    rows = []
    seen = set()
    for record in records:
        row = {k: sync_call(parsers[k], v) if k in parsers else v for k, v in record.items()}
        if policy.unique_keys:
            key = tuple(row[k] for k in policy.unique_keys)
            try:
                if key in seen:raise ValueError('Duplicate CSV record')
                seen.add(key)
            except TypeError:raise ValueError('Unhashable CSV unique key') from None
        if validator is not None and sync_call(validator, MappingProxyType(row)) is not True:
            raise ValueError("CSV record rejected")
        rows.append(row)
    return tuple(rows)


def validate_csv_length(values,actual):
    if type(actual) is not int or actual<0:raise ValueError("Invalid actual size")
    if len(values)>1:raise ValueError("Ambiguous Content-Length")
    if values:
        value=values[0]
        if not isinstance(value,str) or not 1<=len(value)<=20 or not value.isascii() or not value.isdigit():raise ValueError("Invalid Content-Length")
        if int(value)!=actual:raise ValueError("CSV response length mismatch")
    return actual


def parse_csv_chunks(chunks,policy,**options):
    if not isinstance(policy,CsvImportPolicy):raise TypeError("Expected CSV import policy")
    return parse_csv_import(collect_chunks(chunks,max_bytes=policy.max_bytes),policy,**options)

def csv_import_index(rows,policy):
    from itertools import islice
    if not isinstance(policy,CsvImportPolicy) or not policy.unique_keys:raise ValueError("Unique keys required")
    values=tuple(islice(rows,policy.max_rows+1))
    if len(values)>policy.max_rows:raise ValueError("Row budget exceeded")
    index={}
    for row in values:
        if not isinstance(row,dict) or set(row)!=set(policy.header):raise ValueError("Invalid row")
        key=tuple(row[k] for k in policy.unique_keys)
        try:
            if key in index:raise ValueError("Duplicate CSV record")
            index[key]=dict(row)
        except TypeError:raise ValueError("Unhashable CSV unique key") from None
    return index
