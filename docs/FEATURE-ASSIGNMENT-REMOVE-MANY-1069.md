# Implement scoped transactional removal of selected feature overrides

Assignments.remove_many validates up to 100 distinct feature names, then deletes only the selected subject's overrides in one SQL statement.
