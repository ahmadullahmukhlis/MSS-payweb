import pytest
from pyweb.ai_streaming import text_events

def test_split_frames_and_completion():
    chunks=[b'data: {"choices":[{"delta":{"content":"Hel',b'lo"}}]}\n\n',
            b'data: {"choices":[{"delta":{"content":"!"}}]}\r\n\r\n',
            b'data: [DONE]\n\n']
    assert list(text_events(chunks))==["Hello","!"]

def test_truncated_or_oversized_stream():
    with pytest.raises(ValueError,match="completion marker"):
        list(text_events([b'data: {"choices":[]}\n']))
    with pytest.raises(ValueError,match="byte limit"):
        list(text_events([b'x'*100],max_bytes=20))
    with pytest.raises(ValueError,match="line too large"):
        list(text_events([b'x'*100],max_line=20))
    with pytest.raises(ValueError,match="Only text"):
        list(text_events([b'data: {"choices":[{"delta":{"tool_calls":[{}]}}]}\n']))
