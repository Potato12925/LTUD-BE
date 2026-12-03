# Table: users

## Metadata

- Physical table: `public.users`
- Baseline: `docker/init/001_schema.sql`
- ORM model: not supplied; inspect repository before implementation.
- Migration revision: not established.

## Purpose and invariants

Stores account profiles. The source DDL defaults auth_provider to GUEST (the source column table says LOCAL); use GUEST. No password hash or credential storage is specified. Never use a shared guest_local identity for multiple remote users.

## Columns, keys and constraints (authoritative baseline DDL)

```sql
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE,
    avatar_url TEXT,
    university TEXT,
    major TEXT,
    auth_provider TEXT NOT NULL DEFAULT 'GUEST',
    created_at BIGINT NOT NULL
);
```

## Outbound references

None.

## Inbound references

| Related table | Source column | Target column | Cardinality (source to target) | On delete | On update |
|---|---|---|---|---|---|
| [subjects](subjects.md) | `user_id` | `id` | N:1 | CASCADE | NO ACTION |

## Indexes

No additional explicit indexes in baseline. Primary and unique constraints create their own indexes.

## Agent instructions

- Read linked table specifications before changing relationships.
- Preserve epoch milliseconds, identity IDs and database constraints.
- Update both ends of affected references and the migration together.
