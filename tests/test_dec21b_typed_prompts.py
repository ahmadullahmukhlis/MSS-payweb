from pyweb.prompts import Prompts
from io import StringIO
from datetime import date,time
from decimal import Decimal
from uuid import UUID

def test_integer():
    prompts=Prompts(input_stream=StringIO('3\n'),output_stream=StringIO(),interactive=True)
    assert prompts.integer('Count',minimum=1) == 3

def test_decimal():
    prompts=Prompts(input_stream=StringIO('1.25\n'),output_stream=StringIO(),interactive=True)
    assert prompts.decimal('Price') == Decimal('1.25')

def test_date():
    prompts=Prompts(input_stream=StringIO('2026-12-21\n'),output_stream=StringIO(),interactive=True)
    assert prompts.date('Date') == date(2026,12,21)

def test_time():
    prompts=Prompts(input_stream=StringIO('08:30\n'),output_stream=StringIO(),interactive=True)
    assert prompts.time('Time') == time(8,30)

def test_email():
    prompts=Prompts(input_stream=StringIO('a@example.test\n'),output_stream=StringIO(),interactive=True)
    assert prompts.email('Email') == 'a@example.test'

def test_port():
    prompts=Prompts(input_stream=StringIO('8080\n'),output_stream=StringIO(),interactive=True)
    assert prompts.port('Port') == 8080

def test_url():
    prompts=Prompts(input_stream=StringIO('https://example.test\n'),output_stream=StringIO(),interactive=True)
    assert prompts.url('URL') == 'https://example.test'

def test_ip_address():
    prompts=Prompts(input_stream=StringIO('2001:0db8::1\n'),output_stream=StringIO(),interactive=True)
    assert prompts.ip_address('IP') == '2001:db8::1'

def test_uuid():
    prompts=Prompts(input_stream=StringIO('12345678-1234-5678-1234-567812345678\n'),output_stream=StringIO(),interactive=True)
    assert prompts.uuid('UUID') == UUID('12345678-1234-5678-1234-567812345678')

def test_timezone():
    prompts=Prompts(input_stream=StringIO('UTC\n'),output_stream=StringIO(),interactive=True)
    assert prompts.timezone('Zone') == 'UTC'
