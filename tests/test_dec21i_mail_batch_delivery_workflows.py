from pyweb.mail_batch_dispatch_plan import MailItem
from pyweb.mail_batch_dispatch_plan import mail_batch_items, mail_item_bytes, mail_batch_report, mail_batch_split, mail_batch_from_documents, mail_batch_documents, mail_batch_authorized, mail_batch_render, mail_batch_dispatch, mail_batch_require_unique

def test_mail_batch_items():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_items(items)==tuple(items)


def test_mail_item_bytes():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_item_bytes(items[0])>0


def test_mail_batch_report():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_report(items)['count']==1


def test_mail_batch_split():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_split(items,1)==(tuple(items),)


def test_mail_batch_from_documents():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_from_documents([{'recipient':'a@example.test','subject':'Hi','body':'Hello'}])==tuple(items)


def test_mail_batch_documents():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_documents(items)[0]['subject']=='Hi'


def test_mail_batch_authorized():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert len(mail_batch_authorized('from@example.test',items,actor=1,authorize=lambda *a:True))==1


def test_mail_batch_render():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_render([1],lambda v:items[0])==tuple(items)


def test_mail_batch_dispatch():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_dispatch('from@example.test',items,lambda v:True,actor=1,authorize=lambda *a:True)==(True,)


def test_mail_batch_require_unique():
    items=[MailItem('a@example.test','Hi','Hello')]
    assert mail_batch_require_unique(items)==tuple(items)
