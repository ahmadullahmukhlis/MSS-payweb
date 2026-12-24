import io
import pytest
from contextlib import contextmanager
from pyweb.storage_streaming_text import StreamingTextDisk, TextStreamPolicy


class Disk:
    def __init__(self, raw):
        self.files = {"source": raw}
        self.closed = 0

    @contextmanager
    def open_read(self, name):
        with io.BytesIO(self.files[name]) as stream:
            try:
                yield stream
            finally:
                self.closed += 1

    def put_stream(self, name, chunks, *, max_bytes, overwrite):
        if name in self.files and not overwrite:
            raise FileExistsError(name)
        raw = b""
        for chunk in chunks:
            raw += chunk
            if len(raw) > max_bytes:
                raise ValueError("Too large")
        self.files[name] = raw
        return len(raw)


def service(raw, **options):
    return StreamingTextDisk(Disk(raw), policy=TextStreamPolicy(
        **{"max_bytes": 100, "max_line_bytes": 20, "chunk_size": 2, **options}))


def test_utf8_and_crlf_across_chunks():
    assert list(service("é\r\n猫\nlast".encode()).iter_lines("source")) == ["é", "猫", "last"]


def test_empty_records_and_final_newline():
    assert list(service(b"\na\n\n").iter_lines("source")) == ["", "a", ""]
    assert service(b"").count("source") == 0


def test_invalid_utf8_closes_stream():
    s = service(b"\xff\n")
    with pytest.raises(UnicodeError):
        list(s.iter_lines("source"))
    assert s.disk.closed == 1


def test_total_byte_limit():
    with pytest.raises(ValueError):
        list(service(b"abc\ndef", max_bytes=6, max_line_bytes=3).iter_lines("source"))


def test_line_byte_limit():
    with pytest.raises(ValueError):
        list(service(b"abcd\n", max_line_bytes=3).iter_lines("source"))


def test_record_count_limit():
    with pytest.raises(ValueError):
        list(service(b"a\nb\n", max_lines=1).iter_lines("source"))


def test_batches_and_numbered():
    s = service(b"a\nb\nc")
    assert list(s.iter_batches("source", size=2)) == [("a", "b"), ("c",)]
    assert list(s.iter_numbered("source"))[-1] == (3, "c")


def test_bounded_search_validates_entire_input():
    s = service(b"a\na\nb")
    assert s.find("source", "a", maximum=1) == ((1, "a"),)
    with pytest.raises(UnicodeError):
        service(b"a\n\xff").find("source", "a", maximum=1)


def test_transform_and_filter():
    s = service(b"a\nb\n")
    assert s.transform_to("source", "upper", str.upper) == 4
    assert s.disk.files["upper"] == b"A\nB\n"
    assert s.filter_to("source", "only", lambda v: v == "a") == 2
    assert s.disk.files["only"] == b"a\n"


def test_failed_transform_preserves_destination():
    s = service(b"a\nb")
    s.disk.files["target"] = b"old"
    with pytest.raises(ValueError):
        s.transform_to("source", "target", lambda v: "bad\n" if v == "b" else v, overwrite=True)
    assert s.disk.files["target"] == b"old"
    with pytest.raises(TypeError):
        s.filter_to("source", "other", lambda v: 1)
    assert "other" not in s.disk.files
