# Search model import
ModelImport batches integer-keyed ORM rows through an explicit security scope and trusted projection. Wait for each remote task before advancing the saved cursor. Import is not a transactional snapshot; concurrent writes and deletes require a separate sync pipeline. Keep each index inside its intended security boundary. No raw model serialization is performed.
