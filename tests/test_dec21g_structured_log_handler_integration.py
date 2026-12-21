import asyncio,logging,pytest
from pyweb.log_context import current_context,JsonFormatter

async def async_context(): return current_context()

from pyweb.log_context import validated_context, merge_context, require_context, context_with_defaults, bind_log_callback, bind_async_log_callback, configure_context_handler, remove_context_filters, log_record_context, context_field_count

def test_validated_context():
    assert validated_context({'job':'mail'})=={'job':'mail'}


def test_merge_context():
    assert merge_context({'a':1},{'a':2,'b':3})=={'a':2,'b':3}


def test_require_context():
    assert pytest.raises(RuntimeError,require_context,'absent') is not None


def test_context_with_defaults():
    assert context_with_defaults({'source':'worker'})=={'source':'worker'}


def test_bind_log_callback():
    assert bind_log_callback(current_context,job='mail')()=={'job':'mail'}


def test_bind_async_log_callback():
    assert asyncio.run(bind_async_log_callback(async_context,job='mail')())=={'job':'mail'}


def test_configure_context_handler():
    assert isinstance(configure_context_handler(logging.StreamHandler()).formatter,JsonFormatter)


def test_remove_context_filters():
    assert remove_context_filters(configure_context_handler(logging.StreamHandler()))==1


def test_log_record_context():
    assert log_record_context(logging.makeLogRecord({'pyweb_context':{'a':1}}))=={'a':1}


def test_context_field_count():
    assert context_field_count()==0
