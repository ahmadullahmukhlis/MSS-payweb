import csv
import io
import pytest
from pydantic import BaseModel, Field
from pyweb.resources import Resource
from pyweb.resource_csv_export import CsvColumn, ResourceCsvExport


class PublicSchema(BaseModel):
    name: str = Field(serialization_alias="display")
    amount: int


class PublicResource(Resource):
    schema = PublicSchema


def allowed(actor, record):
    return actor == "operator"


def test_public_schema_alias_order_and_bom():
    export = ResourceCsvExport(PublicResource, [
        CsvColumn("amount", "Amount"),
        CsvColumn("display", "Customer", str.upper),
    ], delimiter=";", bom=True)
    data = export.render([{"name":"کابل", "amount":-3, "password":"hidden"}],
                         actor="operator", authorize=allowed)
    assert data.startswith(b"\xef\xbb\xbf")
    assert list(csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=";")) == [
        ["Amount", "Customer"], ["-3", "کابل"]]
    assert b"hidden" not in data


def test_formula_and_response_headers():
    export = ResourceCsvExport(PublicResource, [CsvColumn("display","Name")])
    response = export.response([{"name":"\u200b=1+1","amount":1}], "customers.csv",
                               actor="operator", authorize=allowed)
    assert "'\u200b=1+1" in response.body.decode()
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["content-disposition"] == 'attachment; filename="customers.csv"'


def test_reject_private_fields_and_duplicates():
    for cols in ([CsvColumn("password","Secret")],
                 [CsvColumn("display","Name"), CsvColumn("display","Other")]):
        with pytest.raises(ValueError):
            ResourceCsvExport(PublicResource, cols)


def test_denied_before_formatter():
    def formatter(value):
        pytest.fail("unauthorized record formatted")
    export = ResourceCsvExport(PublicResource, [CsvColumn("display","Name",formatter)])
    with pytest.raises(PermissionError):
        export.render([{"name":"x","amount":1}], actor="other", authorize=allowed)


@pytest.mark.parametrize("limits", [{"max_rows":0},{"max_bytes":5},{"max_cell_bytes":4}])
def test_budgets(limits):
    export = ResourceCsvExport(PublicResource, [CsvColumn("display","Name")], **limits)
    with pytest.raises(ValueError):
        export.render([{"name":"long value","amount":1}], actor="operator", authorize=allowed)


def test_filename_guard():
    export = ResourceCsvExport(PublicResource, [CsvColumn("display","Name")])
    with pytest.raises(ValueError):
        export.response([], "../unsafe.csv", actor="operator", authorize=allowed)
