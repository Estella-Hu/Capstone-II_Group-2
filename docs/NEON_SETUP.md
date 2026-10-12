# Shared Neon PostgreSQL Setup

The team uses a shared Neon PostgreSQL database in AWS US East 2 (Ohio).
Public connection settings are in `configs/neon.env.example`. The hostname
uses Neon's connection pooler.

## Local configuration

1. Prepare the pinned Pneuma backend as described in the repository README.
2. Create its local `.env` from `configs/baseline.env` if it does not exist.
3. Merge the values from `configs/neon.env.example` into that backend `.env`.
4. Obtain your database username and password privately and fill in
   `POSTGRES_USER` and `POSTGRES_PASSWORD` locally.
5. Retain your other backend settings, including your own OpenAI API key.

Pneuma reads `POSTGRES_*` settings. Its psycopg driver reads `PGSSLMODE`
and `PGCHANNELBINDING` from the environment after the backend loads `.env`.
Both security options must be retained.

Never commit `.env`, credential files, or a connection URI containing a
username or password. Do not put real credentials in `configs/*.env`;
those configuration templates are tracked by Git.

## Connection verification

On October 11, 2026, a read-only psycopg connection test succeeded with the
local credentials: authentication, `SELECT 1`, and client-side TLS were
verified. No database schema or data was changed. This verifies connectivity;
it does not confirm that Pneuma's application tables have been initialized.

Each teammate's backend connects to the same PostgreSQL database. Existing
analysis datasets and local workspace files are not shared by this connection.
Keep memory scoped by user and experiment, and do not clear shared records
belonging to other teammates.
