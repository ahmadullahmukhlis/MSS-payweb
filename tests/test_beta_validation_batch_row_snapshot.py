from pyweb.validation import Validator,cross_field_batch,cross_field_batch_report,cross_field_order


def reused_rows():
    row={}
    for index in range(3):
        row.update(start=index,end=index+1)
        yield row


def test_validation_batch_snapshots_reused_mapping_rows():
    validator=Validator({"start":"required|integer","end":"required|integer"})
    expected=[{"start":i,"end":i+1} for i in range(3)]
    assert validator.validate_batch(reused_rows())==expected
    assert list(validator.batch_report(reused_rows())["valid"].values())==expected
    rules={"order":cross_field_order("start","end")}
    assert list(cross_field_batch(validator,reused_rows(),rules))==expected
    assert list(cross_field_batch_report(validator,reused_rows(),rules)["valid"].values())==expected
