# Table: auth_sessions

- Physical table: `public.auth_sessions`; source: `docker/init/001_schema.sql`.
- ORM: `app/models/auth.py`; no Alembic revision for this clean initialization.

| Column | Type | Null | Rule |
| --- | --- | --- | --- |
| id | TEXT | no | Primary key, random session ID |
| user_id | TEXT | no | FK to [users](users.md) |
| refresh_jti | TEXT | no | Unique current refresh JWT ID |
| auth_version | INTEGER | no | Snapshot of user version |
| expires_at | BIGINT | no | Epoch milliseconds |
| revoked_at | BIGINT | yes | Session family revoked on logout/replay |

Indexes: primary key, unique `refresh_jti`, `idx_auth_sessions_user`, `idx_auth_sessions_expiry`.

Outbound FK: `user_id` → [users](users.md).`id` (N:1, ON DELETE CASCADE, ON UPDATE NO ACTION). Inbound: none.
