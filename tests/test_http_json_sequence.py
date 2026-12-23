import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pyweb.http_json_sequence import (
    SequenceDecoder, SequenceLimits, encode_sequence, sequence_records,
    sequence_dependency, sequence_response,
)


def test_every_byte_boundary():
    values = [{"name": "کابل"}, [1, 2], None, 12, True]
    raw = encode_sequence(values)
    assert tuple(sequence_records(bytes([b]) for b in raw)) == tuple(values)


def test_multiline():
    assert tuple(sequence_records([b'\x1e{\n"a": 1\n}\n'])) == ({"a": 1},)


@pytest.mark.parametrize("raw", [
    b'{}\n', b'\x1e12', b'\x1e\n', b'\x1e{"a":1,"a":2}\n',
    b'\x1e1e999\n', b'\x1eNaN\n', b'\x1e"\xff"\n', b'\x1e{}\n\x1e',
])
def test_invalid_sequences(raw):
    with pytest.raises(ValueError):
        tuple(sequence_records([raw]))


def test_budgets():
    with pytest.raises(ValueError):
        encode_sequence([1, 2], SequenceLimits(max_records=1))
    with pytest.raises(ValueError):
        tuple(sequence_records([b'\x1e123\n'], SequenceLimits(max_record=2)))
    with pytest.raises(ValueError):
        encode_sequence([123], SequenceLimits(max_total=3))
    with pytest.raises(ValueError):
        tuple(sequence_records([b'', b''], SequenceLimits(max_chunks=1)))


def test_failed_decoder_cannot_resume():
    decoder = SequenceDecoder()
    with pytest.raises(ValueError):
        decoder.feed(b"junk")
    with pytest.raises(ValueError):
        decoder.feed(b'\x1e{}\n')


def test_request_and_response():
    app = FastAPI()

    @app.post("/")
    def endpoint(rows=Depends(sequence_dependency())):
        return sequence_response(rows)

    with TestClient(app) as client:
        raw = encode_sequence([1, {"a": 2}])
        response = client.post("/", content=raw, headers={"Content-Type": "application/json-seq"})
        assert response.status_code == 200
        assert response.content == raw
        assert response.headers["cache-control"] == "no-store"
        assert client.post("/", content=raw).status_code == 415
        assert client.post("/", content=b'\x1e1', headers={"Content-Type": "application/json-seq"}).status_code == 400
