from pyweb.mail_recipient_batch_plan import recipient_inventory, recipient_domain_counts, recipient_domain_filter, recipient_batch_report, recipient_domain_batches, recipient_changes, recipient_intersection, recipient_require_nonempty, recipient_limit_per_domain, recipient_authorized_batches

def test_recipient_inventory():
    assert recipient_inventory(['a@example.com','a@example.com'])==('a@example.com',)


def test_recipient_domain_counts():
    assert recipient_domain_counts(['a@example.com','b@example.com'])=={'example.com':2}


def test_recipient_domain_filter():
    assert recipient_domain_filter(['a@example.com','b@example.org'],['example.com'])==('a@example.com',)


def test_recipient_batch_report():
    assert recipient_batch_report(['a@example.com'])['recipients']==1


def test_recipient_domain_batches():
    assert recipient_domain_batches(['a@example.com'])=={'example.com':(('a@example.com',),)}


def test_recipient_changes():
    assert recipient_changes(['a@example.com'],['b@example.com'])['added']==('b@example.com',)


def test_recipient_intersection():
    assert recipient_intersection(['a@example.com'],['a@example.com'])==('a@example.com',)


def test_recipient_require_nonempty():
    assert recipient_require_nonempty(['a@example.com'])==('a@example.com',)


def test_recipient_limit_per_domain():
    assert recipient_limit_per_domain(['a@example.com','b@example.com'],limit=1)==('a@example.com',)


def test_recipient_authorized_batches():
    assert recipient_authorized_batches(['a@example.com'],authorize=lambda v:False)==()
