# Table: auth_rate_limits

- Physical table: `public.auth_rate_limits`; source: `docker/init/001_schema.sql`.
- ORM: `app/models/auth.py`; no Alembic revision for this clean initialization.

| Column | Type | Null | Rule |
| --- | --- | --- | --- |
| bucket_key | TEXT | no | Primary key; scope, identifier and purpose |
| window_start | BIGINT | no | Epoch milliseconds |
| attempts | INTEGER | no | 0, nonnegative |
| expires_at | BIGINT | no | Epoch milliseconds |

Index: `idx_auth_rate_expiry`. No foreign keys or inbound references. PostgreSQL advisory transaction locks serialize updates to a bucket across workers.
