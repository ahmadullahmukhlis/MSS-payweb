import asyncio
from email.message import EmailMessage
import pytest
from pyweb.mail_attachment_budget import Attachment,attachment_async_scan_report,attachment_async_scan_attach

def message():
    result=EmailMessage()
    result.set_content("Hello")
    return result

def test_bounded_scans_and_order():
    async def run():
        active=peak=0
        async def scanner(item):
            nonlocal active,peak
            active+=1
            peak=max(peak,active)
            await asyncio.sleep(.001)
            active-=1
            return item.filename!="3.txt"
        rows=[Attachment(f"{i}.txt",b"x") for i in range(8)]
        report=await attachment_async_scan_report(rows,{"scanner":scanner},concurrency=2)
        assert peak==2
        assert report["rejected"]==("3.txt",)
        assert report["accepted"]==tuple(v.filename for v in rows if v.filename!="3.txt")
    asyncio.run(run())

def test_timeout_and_error_fail_closed_without_mutation():
    async def run():
        mail=message()
        async def scanner(item):
            if item.filename=="error":
                raise RuntimeError("scanner down")
            await asyncio.sleep(10)
        rows=[Attachment("error",b"x"),Attachment("slow",b"y")]
        report=await attachment_async_scan_report(rows,{"scanner":scanner},seconds=.001)
        assert report["errors"]==("error","slow")
        with pytest.raises(PermissionError):
            await attachment_async_scan_attach(mail,rows,{"scanner":scanner},seconds=.001)
        assert not list(mail.iter_attachments())
    asyncio.run(run())

def test_authorization_before_scanning():
    async def run():
        async def scanner(item):
            pytest.fail("Unauthorized scan")
        with pytest.raises(PermissionError):
            await attachment_async_scan_report([Attachment("a",b"x")],{"scanner":scanner},actor="user",authorize=lambda a,m:False)
    asyncio.run(run())

def test_all_accepted_attachment():
    async def run():
        mail=message()
        async def scanner(item):
            return True
        result=await attachment_async_scan_attach(mail,[Attachment("a",b"x")],{"scanner":scanner})
        assert result is mail
        assert list(mail.iter_attachments())[0].get_filename()=="a"
    asyncio.run(run())

def test_cancelled_scanner_never_attaches():
    async def run():
        mail=message()
        async def scanner(item):
            raise asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):
            await attachment_async_scan_attach(mail,[Attachment("a",b"x")],{"scanner":scanner})
        assert not list(mail.iter_attachments())
    asyncio.run(run())
