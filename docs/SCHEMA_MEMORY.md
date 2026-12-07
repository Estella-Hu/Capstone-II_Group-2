# Schema Memory Storage

The team backend extends the pinned Pneuma app without editing its source.
Existing DuckDB datasets and prebuilt retrieval indices remain in the upstream
checkout. Neon stores authentication, the existing Knowledge Store, and a new
`schema_memories` table.

See [the paper experiment guide](../results/paper-experiments.md#relationship-to-the-application-backend)
for the validated save path used in the multi-turn experiment and its
relationship to this backend.

## Run the backend

1. Prepare the pinned upstream checkout and Python dependencies from the README.
2. Configure the team's local `.env` with the Neon settings, private database
   credentials, and a private `ADMIN_PASSWORD`. Keep baseline memory switches
   disabled until the controlled memory experiments are implemented.
3. If upstream is outside this repository, add
   `PNEUMA_UPSTREAM_PATH=/absolute/path/to/pneuma-seeker` to the local `.env`.
   Otherwise the default is `pneuma-seeker/` inside this repository.
4. From the team repository root, using the prepared Python environment, run:

   ```bash
   python -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
   ```

Open `http://localhost:8001/docs`. The original `/api/auth`, `/api/chat`,
`/api/index`, and `/api/memory` routes are retained. Set the UI backend base URL
to `http://localhost:8001` if using this port.

Startup initializes the upstream tables first and creates `schema_memories`
if absent. It does not import benchmark history or change analysis datasets.

## Storage API

Use a bearer token returned by `POST /api/auth/login`.

- `POST /api/schema-memory/entries`: save a past analysis state.
- `GET /api/schema-memory/entries?domain=environment&limit=20&offset=0`:
  list the authenticated user's records, optionally filtered by domain.
- `DELETE /api/schema-memory/entries/{memory_id}`: delete the caller's record.

Example create body:

```json
{
  "session_id": "past-session-id",
  "domain": "environment",
  "question": "Compare freshwater beach exceedance rates by year.",
  "intent_summary": "Yearly freshwater water-quality comparison.",
  "target_schema": {
    "annual_rates": {"columns": ["year", "exceedance_rate"]}
  },
  "script": "result = annual_rates.sort_values('year')",
  "user_definitions": {"rounding": 2},
  "run_id": "history-run-id"
}
```

`target_schema` stores the table/column structure of T; `script` stores S as
text. Scripts are not executed by these routes. Ownership is assigned from
authentication; client-supplied user IDs are rejected. Other users' records
cannot be listed or deleted through these endpoints.

Only save reviewed, converged history states for experiments. This initial API
does not certify convergence or automatically save chats. Schema Memory uses user/domain-scoped PostgreSQL full-text retrieval (no embeddings)
and supplies historical T/S and intent to the Conductor only when the separate
Schema Memory control is enabled. The upstream `use_memory` switch continues
to control Knowledge Store behavior separately.

## Live verification

From the repository root:

```bash
RUN_NEON_TESTS=1 python -m pytest tests/test_schema_memory_live.py -q
```

These opt-in tests start the full app, verify admin login, register temporary
users, test existing memory persistence and Schema Memory round trips, and
check cross-user isolation. Temporary users and their test records are removed.
App startup leaves the shared application tables and bootstrap admin in place.
The tests make no LLM or embedding API calls. Upstream logs bearer tokens, so
logging is suppressed during these authenticated tests; keep runtime logs private.

When sharing the database, never truncate all users' memory for an experiment.
Keep history and held-out tasks separate, and scope experiment records by user
and run ID. Public database credentials must be rotated before wider use.

## Verification result (October 11, 2026)

The two live integration tests and ten existing scoring tests passed. The
running HTTP server also passed health, admin login, Schema Memory listing,
and logout checks. Neon contains the expected application tables, including
`schema_memories`. Temporary test users were confirmed removed. No paid model
calls were made. End-to-end analysis and dependency parity with the original
baseline environment were not tested in this storage-only change.

## Model endpoint isolation

The launcher treats the repository's local `.env` as authoritative. It selects
`OPENAI_BASE_URL` from that file, defaulting to `https://api.openai.com/v1`,
instead of inheriting a desktop agent's local model proxy. Keep
`OPENAI_API_KEY` private. To intentionally use a compatible endpoint, set its
URL explicitly in the local `.env` and confirm it returns ordinary text/JSON
rather than injecting native tool calls that Pneuma does not handle.

After editing model settings, restart the backend and use a fresh conversation.

## Analysis smoke test and current limitation

After endpoint isolation, the original 2013 beach-water question successfully
retrieved the dataset, but its first answer was still wrong: 4.082%, without
executing S. Do not treat a completed response or a plausible number as verified.

The following follow-up was validated in the same session with Memory and Plan
mode disabled:

> Use violation=True as the indicator of bacterial exceedance; a separate closure
> table is not required. Use all records in water_body_testing_2013 as the
> denominator. Please actually execute a calculation script against the table,
> count the total samples and violation=True rows, then calculate
> (violations / total samples) * 100 rounded to three decimal places.
> Do not infer or invent counts from table previews.

The resulting execution returned 738 / 15,388 * 100 = 4.796%, matching the
benchmark and an independent read-only SQL check. State confirmed
`is_S_executed=True`. This is a successful clarified multi-turn smoke test,
not a successful original single-turn baseline. Review execution evidence before
saving a state as trusted history. The final-response numeric guard now falls back to the actual execution preview
when generated prose contains numbers unsupported by that preview or the current
question. This conservative check does not prove semantic correctness or verify
that every filter matches the requested scope.

## Team UI and controlled comparison

The modified upstream UI is maintained in `ui/`; see `ui/UPSTREAM.md` for provenance.
Copy `ui/.env.example` to `ui/.env.local`, run `npm ci`, then `npm run build`
and `npm start` from `ui/`. The backend defaults to port 8001; the UI uses port 3000.
Keep local credentials out of Git.

Knowledge Store and Schema Memory are independent controls, both initially off.
The backend baseline disables Knowledge Store. Schema Memory supports listing,
removing, and explicitly saving reviewed analyses after script execution.
Saving preserves table column structure, the script, user scope, and source session;
it does not copy entire datasets. The panel reports which histories were supplied
for the last request.

Compare identical prompts in separate fresh chats with Knowledge Store off.
In a local user-observed comparison, Schema Memory off requested clarification
of the previous scope, while Schema Memory on returned 15,388 samples, 738
violations, and 4.796%. The backend execution log and independent CSV count
confirmed those numbers. An earlier generated response reported different
counts despite correct execution; the numeric guard was added for this failure.
This is a development smoke test, not a controlled aggregate accuracy result.
The guard applies to both conditions and must be kept constant across comparisons.

## Lifecycle: usage tracking, compression, and purge

Entries are `active`, `compressed`, or `purged` (soft-deleted). The policy is a
design choice of ours, not prescribed by the literature, and it changes what the
Conductor sees. Treat it as an experimental variable: keep it off or fixed during
main runs, and never let it touch held-out history. Every operation is logged in
`schema_memory_ops` (`GET /api/schema-memory/operations`).

- **Usage:** each retrieval increments `retrieval_count` and sets
  `last_retrieved_at`. Retrieval only means the entry outranked others; an entry
  is credited in `converged_count` only when the session that retrieved it ends in
  a reviewed save through `/from-chat` (once per session).
- **Compression:** keeps `intent_summary`, `target_schema`, and `user_definitions`;
  replaces `script` with a deterministic head/tail digest (no LLM) and moves the
  full script to `schema_memory_cold`. Compressed entries are still retrieved.
- **Purge:** soft-delete with a grace period (`purge_after`); purged entries are
  hidden from listing (unless `?status=purged|all`) and retrieval, then hard-deleted
  by a later maintenance run. `restore` recovers a compressed or purged entry.
- **Pinning:** entries with non-empty `user_definitions` are pinned automatically
  (existing ones backfilled once). Pinned entries are never compressed or purged.
- **Maintenance:** `POST /api/schema-memory/maintenance` (dry run by default) acts
  only on the caller's entries and moves each at most one stage per run. Applying
  requires `SCHEMA_MEMORY_LIFECYCLE=on`; nothing runs automatically. Manual
  `POST /entries/{id}/{pin|unpin|compress|purge|restore}` works regardless.

Settings (env): `SCHEMA_MEMORY_LIFECYCLE` (default `off`),
`SCHEMA_MEMORY_COMPRESS_DAYS` (30), `SCHEMA_MEMORY_PURGE_DAYS` (90),
`SCHEMA_MEMORY_GRACE_DAYS` (14), `SCHEMA_MEMORY_PROTECTED_RUN_IDS` (comma-separated
`run_id`s that every policy operation skips). Age is measured from the latest of
last retrieval, last state change, and creation.

Verification status: code compiles; the new live test
(`test_lifecycle_policy_pinning_restore_and_audit`) was written but not yet run,
since this checkout has no `.env` or upstream clone (unverified).
