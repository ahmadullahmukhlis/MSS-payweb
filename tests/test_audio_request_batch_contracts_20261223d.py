import pytest
from pyweb import ai_audio as m

def test_audio_format():
    assert m.audio_format('wav')=='audio/wav'

def test_audio_input_report():
    assert m.audio_input_report(b'abc')['bytes']==3

def test_audio_language():
    with pytest.raises(ValueError):m.audio_language('en-US')

def test_speech_request():
    assert m.speech_request('hello',model='tts',voice='alloy')['input']=='hello'

def test_transcription_request():
    assert m.transcription_request(b'abc',model='asr',language='ps')['data']['language']=='ps'

def test_speech_segments():
    assert m.speech_segments('hello world',maximum=5)==('hello','world')

def test_speech_batch():
    with pytest.raises(ValueError):m.speech_batch(None,[],model='tts',voice='alloy')

def test_transcribe_batch():
    with pytest.raises(ValueError):m.transcribe_batch(None,[b''],model='asr')

def test_audio_digest():
    assert len(m.audio_digest(b'a'))==64

def test_audio_response():
    assert m.audio_response(b'a',filename='speech.mp3').headers['content-type']=='audio/mpeg'
