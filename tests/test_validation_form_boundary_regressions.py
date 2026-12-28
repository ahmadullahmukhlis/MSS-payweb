import pytest

from pyweb import (
    validation_column_mapping_rules as mapping,
    validation_csv_contract_rules as csv,
    validation_duration_plan_rules as duration,
    validation_embedding_quality_rules as quality,
    validation_header_map_rules as headers,
    validation_include_policy_rules as include,
    validation_json_lines_rules as ndjson,
    validation_language_preferences_rules as languages,
    validation_locale_bundle_rules as locales,
    validation_range_sets_rules as intervals,
    validation_rollout_weights_rules as rollout,
    validation_upload_manifest_rules as upload,
)
from pyweb.form_request import FormRequest


@pytest.mark.parametrize("rule,value,accepted", [
    (intervals.exact_partition(1, 6), [[3, 6], [1, 3]], True),
    (include.root_limit(["a"], 1), " ", True),
    (include.branch_width(["a.b", "a.b.c"], "a", 1), "a.b,a.b.c", True),
    (ndjson.column_types({"v": type(None)}), "{}", False),
    (ndjson.column_types({"v": type(None)}), '{"v":null}', True),
    (csv.safe_cells(), "=unsafe\ntext", False),
    (csv.cell_budget(20), "a\n\ud800", False),
    (languages.preferred_locale(["en-US"]), "en-US", True),
    (languages.unique_languages(), "en;q=0,EN", False),
    (quality.component_energy(0.7), [1e-220, 0], False),
    (headers.byte_budget(100), {"Title": "\ud800"}, False),
    (locales.placeholder_parity(), {"en": ":name", "fr": "::name"}, False),
    (locales.placeholder_parity(), {"en": ":name", "fr": ":name :name"}, True),
    (locales.regional_fallback(), {"en_US": "text"}, False),
    (locales.regional_fallback(), {"en_US": "text", "EN": "text"}, True),
    (upload.file_directory_conflicts(), [{"path":"A", "size":1}, {"path":"a/b", "size":1}], False),
    (upload.folder_budget(1), [{"path":"A/x", "size":1}, {"path":"a/y", "size":1}], False),
    (upload.total_bytes(8), [{"path":"a\x00b", "size":1}], False),
    (rollout.active_variants(1, 2), [{"variant":"v", "weight":1}]*2, False),
    (duration.deadline_reserve(0.3, 0.1), ["PT0.2S"], True),
    (duration.stage_bounds([(0.1, 0.1)]), ["PT0.1S"], True),
])
def test_request_edge(rule, value, accepted):
    form = FormRequest({"v": [rule]}, authorize=lambda *_: True)
    assert (not form.errors({"v": value})) is accepted


@pytest.mark.parametrize("rule,value", [
    (csv.header_order(iter(["id"])), "id\n1"),
    (csv.unique_columns(iter(["id"])), "id\n1\n2"),
    (csv.populated_columns(iter(["id"])), "id\n1"),
    (mapping.required_targets(iter(["id"])), {"source": "id"}),
    (locales.required_locales(iter(["en"])), {"en": "Hello"}),
])
def test_reusable_rule(rule, value):
    form = FormRequest({"v": [rule]}, authorize=lambda *_: True)
    for _ in range(2):
        assert form.validate({"v": value}) == {"v": value}
