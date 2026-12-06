# Backend implementation status

Implemented: health, guest user CRUD with auth bypass prevention, and the ten email/password auth routes documented in [API contract](docs/project/API_CONTRACT.md). Auth uses Gmail SMTP as transport, persistent OTP challenges, one-time reset grants, persistent rate buckets and JWT session families. Google Sign-In, linking, SMS and login OTP are not implemented.

Database source is `docker/init/001_schema.sql` for a **new empty PostgreSQL volume**. This task intentionally has no Alembic migration, following the owner's explicit clean-recreation instruction; the generic migration recommendation in `docs/database-rules.md` does not apply to this one-time initialization. Existing database volumes are not changed by editing SQL.

Configuration still requires independent strong `SECRET_KEY`, `JWT_SECRET_KEY`, `OTP_HMAC_KEY`, and sender Gmail App Password. Live Gmail delivery is not exercised by automated tests. See README for initialization and smoke test commands.
