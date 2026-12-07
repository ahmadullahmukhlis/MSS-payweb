# Nested validation

NestedValidator composes Object, Each and Field nodes. It uses existing flat validation rules for leaves, preserves validated nested structures, and rejects or strips unknown object keys at each explicitly declared object level. Fields are required by default; nullable and optional are independent flags. Each validates every list item, with length and global complexity budgets. Error keys use dot paths with array indices; custom messages accept exact paths and wildcard paths such as items.*.quantity.

    from pyweb.nested_validation import NestedValidator, Object, Each, Field

    validator = NestedValidator(Object({
        'items': Each(Object({
            'sku': Field('string|min:1'),
            'quantity': Field('integer|min:1')
        }), min_items=1, max_items=50)
    }), messages={'items.*.quantity': 'Choose a positive integer.'})

    validated = validator.validate_http(payload)

The tree schema is explicit Python, rather than PHP-style wildcard rule strings. Field is a leaf: if a leaf rule accepts a dictionary or list, the whole value is retained; use Object/Each for field projection. Existing Rule callbacks receive the leaf's local value mapping, not arbitrary sibling paths. Cross-field conditional rules, database existence/uniqueness, localized rule catalogs and upload validation are separate work. Unknown input key names are not reflected in errors. Configure raw HTTP body limits independently; node budgets apply after parsing. This is validation, not authorization.
