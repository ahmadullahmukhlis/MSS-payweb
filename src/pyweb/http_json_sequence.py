"""Strict, fail-closed RFC 7464 JSON text sequences."""
import json
from dataclasses import dataclass

from fastapi import HTTPException, Request
from starlette.responses import Response

from .http_json_body_strict import decode_strict_json

MEDIA_TYPE = "application/json-seq"


@dataclass(frozen=True)
class SequenceLimits:
    max_record: int = 65536
    max_records: int = 1000
    max_total: int = 8 * 1024 * 1024
    max_chunks: int = 100000

    def __post_init__(self):
        for value, ceiling in ((self.max_record, 1048576),
                               (self.max_records, 10000),
                               (self.max_total, 16777216),
                               (self.max_chunks, 1000000)):
            if type(value) is not int or not 1 <= value <= ceiling:
                raise ValueError("Invalid sequence budget")


def encode_record(value, limits=SequenceLimits()):
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False,
                     separators=(",", ":")).encode("utf-8")
    if len(raw) > limits.max_record:
        raise ValueError("Record exceeds budget")
    return b"\x1e" + raw + b"\n"


def encode_sequence(values, limits=SequenceLimits()):
    output = bytearray()
    for index, value in enumerate(values):
        if index >= limits.max_records:
            raise ValueError("Record count exceeded")
        record = encode_record(value, limits)
        if len(output) + len(record) > limits.max_total:
            raise ValueError("Sequence exceeds budget")
        output.extend(record)
    return bytes(output)


class SequenceDecoder:
    def __init__(self, limits=SequenceLimits()):
        self.limits = limits
        self.pending = bytearray()
        self.started = self.finished = self.failed = False
        self.count = self.total = self.chunks = 0

    def _record(self):
        if not self.pending.endswith(b"\n"):
            raise ValueError("Missing JSON record terminator")
        if self.count >= self.limits.max_records:
            raise ValueError("Record count exceeded")
        value = decode_strict_json(bytes(self.pending[:-1]),
                                   max_bytes=self.limits.max_record)
        self.pending.clear()
        self.count += 1
        return value

    def feed(self, chunk):
        if self.finished or self.failed:
            raise ValueError("Decoder closed")
        try:
            if type(chunk) is not bytes:
                raise TypeError("Expected bytes")
            self.total += len(chunk)
            self.chunks += 1
            if self.total > self.limits.max_total or self.chunks > self.limits.max_chunks:
                raise ValueError("Sequence exceeds budget")
            rows = []
            pieces = chunk.split(b"\x1e")
            for index, part in enumerate(pieces):
                if index:
                    if self.started:
                        rows.append(self._record())
                    self.started = True
                if part:
                    if not self.started:
                        raise ValueError("Missing JSON record separator")
                    if len(self.pending) + len(part) > self.limits.max_record + 1:
                        raise ValueError("Record exceeds budget")
                    self.pending.extend(part)
            return tuple(rows)
        except Exception:
            self.failed = True
            raise

    def finish(self):
        if self.finished or self.failed:
            raise ValueError("Decoder closed")
        self.finished = True
        return (self._record(),) if self.started else ()


def sequence_records(chunks, limits=SequenceLimits()):
    decoder = SequenceDecoder(limits)
    for chunk in chunks:
        yield from decoder.feed(chunk)
    yield from decoder.finish()


def sequence_response(values, limits=SequenceLimits()):
    return Response(encode_sequence(values, limits), media_type=MEDIA_TYPE,
                    headers={"Cache-Control": "no-store",
                             "X-Content-Type-Options": "nosniff"})


async def sequence_request(request, limits=SequenceLimits()):
    content_types = request.headers.getlist("content-type")
    if len(content_types) != 1 or content_types[0].strip().lower() != MEDIA_TYPE:
        raise HTTPException(415, "Expected JSON text sequence")
    lengths = request.headers.getlist("content-length")
    if len(lengths) > 1 or (lengths and (
            not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 20)):
        raise HTTPException(400, "Invalid Content-Length")
    if lengths and int(lengths[0]) > limits.max_total:
        raise HTTPException(413, "Sequence too large")
    decoder = SequenceDecoder(limits)
    rows = []
    try:
        async for chunk in request.stream():
            rows.extend(decoder.feed(chunk))
        rows.extend(decoder.finish())
        if lengths and int(lengths[0]) != decoder.total:
            raise ValueError("Length mismatch")
    except (ValueError, UnicodeError, RecursionError):
        raise HTTPException(400, "Invalid JSON sequence") from None
    return tuple(rows)


def sequence_dependency(limits=SequenceLimits()):
    async def dependency(request: Request):
        return await sequence_request(request, limits)
    return dependency

def decode_sequence(raw,limits=SequenceLimits()):
    if not isinstance(raw,bytes):raise TypeError("Expected bytes")
    return tuple(sequence_records((raw,),limits))

def validated_sequence(values,validator,limits=SequenceLimits()):
    from .orm_tools import sync_call
    if not callable(validator):raise TypeError("Expected validator")
    rows=decode_sequence(encode_sequence(values,limits),limits)
    for row in rows:
        if sync_call(validator,row) is not True:raise ValueError("Sequence record rejected")
    return rows

def validated_sequence_response(values,validator,limits=SequenceLimits()):
    return sequence_response(validated_sequence(values,validator,limits),limits)

async def validated_sequence_request(request,validator,limits=SequenceLimits()):
    from .orm_tools import sync_call
    if not callable(validator):raise TypeError("Expected validator")
    rows=await sequence_request(request,limits)
    if any(sync_call(validator,row) is not True for row in rows):raise HTTPException(422,"Sequence record rejected")
    return rows

def validated_sequence_dependency(validator,limits=SequenceLimits()):
    async def dependency(request:Request):
        return await validated_sequence_request(request,validator,limits)
    return dependency
