# Require record membership in the original limited ORM scope

Limited scopes are checked before primary-key selection. The limited path loads the matching model with its normal loader configuration, not custom query loader options.

Ten regression cases.

Run `pytest tests/test_orm_scoped_existence_contract.py tests/test_orm_scoped_existence_contract_b58.py`.
