# Transcript storage and history

VoxScript saves each transcript as one row in `transcripts`. The same table supports typed notes and recorded speech. It stores text and duration. It has no columns for raw audio or English translation previews.

## Request flow

```mermaid
flowchart TD
    A[React dashboard] --> B[FastAPI notes endpoint]
    B --> C[Derive owner from browser cookie]
    C --> D[SQLAlchemy Core]
    D -->|PostgreSQL URL configured| E[(Neon PostgreSQL)]
    D -->|DATABASE_URL unset| F[(Local SQLite history.db)]
```

[Database setup](../backend/database.py) reads the root environment file and configures one engine. A PostgreSQL URL uses the psycopg driver. With no DATABASE_URL, SQLite creates history.db in the working directory. Switching engines does not copy existing records. SQLAlchemy creates missing tables on startup. Changes to existing columns require a migration.

## Schema

| Column | SQLAlchemy type | Purpose |
| --- | --- | --- |
| id | String, primary key | Server-generated identifier from 16 random bytes, encoded as 32 hexadecimal characters |
| owner | String, indexed | SHA-256 digest of the browser token used to scope history |
| title | String | Editable title |
| content | Text | Editable transcript, including mixed-language text |
| seconds | Integer | Recording duration in seconds |
| created | String | UTC creation time in ISO 8601 format, preserved across edits |

The [FastAPI request model](../backend/main.py) strips surrounding whitespace and requires 1–120 characters for the title and 1–100,000 for the content. Duration defaults to zero and must be between 0 and 86,400 seconds inclusive. These limits are enforced by the API. The database permits nulls in all columns except the primary key.

## CRUD behaviour

| Request | Result |
| --- | --- |
| POST /api/notes | Creates a row for the current browser and returns 201 with the saved note |
| GET /api/notes | Returns only the current browser's notes, newest first, excluding the owner field |
| PUT /api/notes/{uid} | Replaces title, content and duration. Include seconds to retain the original duration |
| DELETE /api/notes/{uid} | Deletes the matching note for the current browser |

Writes run in transactions. Updates and deletes check both ID and owner. An unknown ID and an ID owned by another browser both return 404. Invalid note fields return 422.

## Diagnosing missing history

The dashboard establishes an HttpOnly cookie named `vox` through the notes API. This provides browser-specific history without account sign-in. A new browser profile, cleared cookies or a different tunnel hostname can produce an empty list while earlier rows still exist.

1. Open the dashboard at the original hostname in the original browser profile.
2. Check `/api/health` for the active database and `/api/history-status` for the visible count. A browser value of `missing` means the request carried no history cookie.
3. Compare with this read-only query in Neon. The counts cover the whole table, so they may exceed the dashboard totals.

```sql
SELECT COUNT(*) AS total_transcripts,
       COUNT(DISTINCT owner) AS browser_identities,
       COALESCE(SUM(seconds), 0) AS recorded_seconds
FROM transcripts;
```

Never publish the database URL or cookie value. Keep the owner filter in place when investigating missing notes.

## Regression checks

From the repository root with the Python environment active, run the [API tests](../tests/test_app.py) and [history tests](../tests/test_history.py).

```sh
python -m unittest discover -s tests -v
```

For a manual check, save a disposable note, edit it and refresh. Verify that the edit persists, that a private window cannot see the note, and that deleting it in the original window removes it after refresh.
