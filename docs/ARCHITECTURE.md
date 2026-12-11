# Architecture

## Components

**Frontend (`frontend/index.html`)**: one self-contained page with no build step.
- *Audio:* the Web Audio API produces the reference tones, the tanpura drone and the clicks. The mic is read
  through an `AnalyserNode` every 30 ms.
- *Pitch:* YIN pitch detection runs on the newest 1–2k samples. A loudness gate, calibrated from room noise
  before each take, rejects silence.
- *Scoring:*
  - Each note's pitch is the median of its settled frames.
  - Its timing is the first in-tune frame after removing the device's audio delay, which is measured by the
    Calibrate button.
  - A repeated note only counts if it is re-struck.
- *Offline-first:* without a server everything is kept in `localStorage`. With the API, takes sync to an account.

**Backend (`backend/`)**: FastAPI, SQLAlchemy 2.0, Alembic and PostgreSQL.

```
app/
  core/       config (pydantic-settings), database session, password hashing + JWT
  models/     User, Melody, Take, TakeNote
  schemas/    request/response models with validation
  api/routes/ auth, melodies, takes, progress, health
  services/   melody parsing, streak + weak-note analytics, seeding
  data/       built-in melodies (seeded on startup, upserted by slug)
```

## Data model

```mermaid
erDiagram
    USER ||--o{ TAKE : records
    MELODY ||--o{ TAKE : "performed in"
    TAKE ||--|{ TAKE_NOTE : contains
    USER { int id string email string display_name string password_hash datetime created_at }
    MELODY { int id string slug string title string category int bpm int sa_midi text spec }
    TAKE { int id int user_id int melody_id string mode string instrument string level float score float pitch_error_cents float timing_error_ms int notes_heard int notes_total datetime created_at }
    TAKE_NOTE { int id int take_id int note_index int target_midi string status float cents float ms }
```

Storing per-note results (not just the overall score) is what makes the **weak-notes** analysis possible. Notes
are grouped by scale degree relative to Sa, `(target_midi − sa_midi) mod 12`, so the same Ga sung in different
octaves counts together.

## Decisions

| Decision | Why |
|---|---|
| Score in the browser, store results on the server | Real-time audio stays local (latency, privacy, cost). The server re-derives counts from per-note data. |
| Personal bests compared only within the same melody, mode, instrument and phrase | A violin take and a vocal take aren't comparable. |
| Streaks computed in the user's time zone (`X-Timezone`) | A take at 1 am IST must not count as "yesterday" in UTC. |
| bcrypt over a SHA-256 pre-hash | bcrypt ignores bytes past 72 (and bcrypt ≥ 5 rejects them); the pre-hash keeps long passphrases fully significant. |
| Identical error for wrong password and unknown email | Prevents account enumeration. |
| Sync SQLAlchemy sessions | Simple, well understood; FastAPI runs sync endpoints in a thread pool. Revisit if load demands it. |
| API serves the frontend | One origin means no CORS setup, and one container to deploy. |
