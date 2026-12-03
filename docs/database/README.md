# PostgreSQL Schema Registry

- Database: `learngraph_db`; schema: `public`; engine: PostgreSQL 17.
- Baseline: `docker/init/001_schema.sql`; eight tables converted from Android SQLite specification.
- Read affected table files and their references. The template is not a physical table.
- Use BIGINT epoch milliseconds, BIGINT identity IDs, JSONB for JSON fields, BOOLEAN for flags. Keep users.id as TEXT.
- Source DDL takes precedence for auth_provider default (GUEST).
- No seed data, authentication credentials, cloud sync or file upload implementation is included.
- Do not expose shared guest_local identity across remote users.
- Cross-subject and graph invariants require service validation; JSON node IDs have no FK.

## Table index

- [users](users.md)
- [subjects](subjects.md)
- [document_scans](document_scans.md)
- [concept_nodes](concept_nodes.md)
- [concept_edges](concept_edges.md)
- [diagnostic_questions](diagnostic_questions.md)
- [quiz_attempts](quiz_attempts.md)
- [study_sessions](study_sessions.md)

## Template

- [_table-template.md](_table-template.md)
