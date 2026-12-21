from pyweb.mail_smtp_result_policy import smtp_code, smtp_response_category, smtp_recipient_report, smtp_retry_plan, smtp_delivery_complete, smtp_require_accepted, smtp_merge_retry_results, smtp_refusal_codes, smtp_sendmail_outcomes, smtp_outcome_counts

def test_smtp_code():
    assert smtp_code(250)==250


def test_smtp_response_category():
    assert smtp_response_category(450)=='temporary_failure'


def test_smtp_recipient_report():
    assert smtp_recipient_report({'a@example.test':250})['counts']['accepted']==1


def test_smtp_retry_plan():
    assert smtp_retry_plan({'a@example.test':450},attempt=1)['delay_seconds']==30


def test_smtp_delivery_complete():
    assert smtp_delivery_complete({'a@example.test':250})


def test_smtp_require_accepted():
    assert smtp_require_accepted({'a@example.test':250})==('a@example.test',)


def test_smtp_merge_retry_results():
    assert smtp_merge_retry_results({'a@example.test':450},{'a@example.test':250})=={'a@example.test':250}


def test_smtp_refusal_codes():
    assert smtp_refusal_codes({'a@example.test':(450,b'busy')})=={'a@example.test':450}


def test_smtp_sendmail_outcomes():
    assert smtp_sendmail_outcomes(['a@example.test'],{})=={'a@example.test':250}


def test_smtp_outcome_counts():
    assert smtp_outcome_counts({'a@example.test':550})['failed']==1
