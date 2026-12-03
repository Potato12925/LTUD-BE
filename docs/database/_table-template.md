# Table: <table_name>

Status: TEMPLATE ONLY. Not a real table or approved schema.

## Metadata

| Property | Value |
| --- | --- |
| Physical table name | TBD |
| Purpose | TBD |
| SQLAlchemy model / path | TBD |
| Migration revision | TBD |
| Lifecycle / ownership | TBD |

## Columns

| Column | SQL type | Nullable | Default (client/server) | Key / constraint | Description |
| --- | --- | --- | --- | --- | --- |
| <column_name> | TBD | TBD | TBD | TBD | TBD |

## Primary key

- Name: TBD
- Ordered columns: TBD
- Generation strategy: TBD

## Outbound references (foreign keys owned by this table)

| FK name | Local columns | Referenced table document | Target columns | Cardinality (local to target) | ON DELETE | ON UPDATE |
| --- | --- | --- | --- | --- | --- | --- |
| <fk_name> | TBD | TBD | TBD | TBD | TBD | TBD |

## Inbound references (foreign keys owned by other tables)

| FK name | Referencing table document | Source columns | Local target columns | Cardinality (source to this table) | ON DELETE | ON UPDATE |
| --- | --- | --- | --- | --- | --- | --- |
| <fk_name> | TBD | TBD | TBD | TBD | TBD | TBD |

## Indexes and constraints

| Name | Kind | Ordered columns / expression | Purpose |
| --- | --- | --- | --- |
| <name> | TBD | TBD | TBD |

## ORM-only relationships (if applicable)

| Attribute | Related table document | Cardinality | Loading / cascade policy |
| --- | --- | --- | --- |
| <attribute> | TBD | TBD | TBD |

## Business invariants

- TBD

## Schema change history

| Revision | Change |
| --- | --- |
| TBD | TBD |

## Documentation instructions

- Copy this file only for an approved table; replace the title, status and all placeholders with confirmed facts or explicitly marked unknowns.
- Use relative links such as `[<target_table>](<target_table>.md)` for confirmed referenced tables. The example is code, not a real relationship.
- Preserve column ordering for composite keys and foreign keys. Record actual referential actions; do not guess defaults.
- Mirror each outbound reference in the target table's inbound section; handle self-references in this file.
- Use `None` for confirmed empty sections and `Unknown` for unverified facts.
- Do not add secrets, production records or unapproved schema.
- Keep the completed file at or below 300 lines.
