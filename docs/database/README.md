# Database Schema Index

Status: TEMPLATE ONLY. No approved domain schema has been supplied.

## Metadata

| Property | Confirmed value |
| --- | --- |
| Engine | TBD (MySQL proposed) |
| Engine version | TBD |
| Database name | TBD |
| Charset / collation | TBD |
| Timezone policy | TBD |
| Migration baseline | TBD |

## Confirmed tables

None documented. This does not assert that a live database is empty.

| Table | Schema document | Purpose |
| --- | --- | --- |

## Agent instructions

- Read [database rules](../database-rules.md) before changing persistence.
- Read the relevant table files and follow their inbound and outbound reference links.
- Use [_table-template.md](_table-template.md) for each newly approved table.
- Name each table document `<table_name>.md`, matching the physical table name.
- Register only confirmed tables in the index; do not register the template.
- Update affected table documents, reciprocal references, and this index together.
- Verify facts against approved requirements, models, and migrations; report discrepancies.
- Do not infer schema from placeholders or expose credentials or real personal data.
- Keep each file at or below 300 lines. If the index grows, use linked index partitions without splitting individual table documents.
