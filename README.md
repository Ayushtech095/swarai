# swarai

**A browser-based riyaz companion for singers and instrumentalists.** Sing or play a melody and get per-note
feedback on pitch (in cents) and timing (in ms), a tanpura drone, sargam notation, streaks, personal bests, and
an analysis of which notes keep going wrong across your sessions.

```
frontend/  Single-file web app: real-time pitch detection (YIN), scoring, visual feedback
backend/   FastAPI + PostgreSQL: accounts, saved takes, streaks, history, weak-note analytics
```

## Quick start

```bash
cp .env.example .env        # optional for local use; required (with a real secret) for production
make up                     # or: docker compose up --build
```

Open **http://localhost:8000** for the app and **http://localhost:8000/docs** for the interactive API docs.

No Docker? Run it with SQLite instead:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
SWARAI_FRONTEND_DIR=../frontend uvicorn app.main:app --reload
```

The frontend also works on its own: open `frontend/index.html` directly and it runs fully offline, keeping
history on the device. When it is served by the API, it shows **Sign in** and syncs takes to the account.

## How it works

```mermaid
flowchart LR
    Mic[Microphone] --> WA[Web Audio<br/>AnalyserNode]
    WA --> YIN[YIN pitch detection<br/>every 30 ms]
    YIN --> Score[Scoring in the browser<br/>pitch ± cents · onset timing]
    Score --> UI[Chart · score ring · coaching tips]
    Score -- "POST /api/takes" --> API[FastAPI]
    API --> PG[(PostgreSQL)]
    API -- "streak · PB · weak notes" --> UI
```

**Why scoring happens in the browser:** pitch detection needs the raw audio at about 33 frames a second.
Streaming that to a server would add latency and cost, and would mean uploading people's voices. The browser
sends only the per-note results (target note, status, cents off, ms off). The server derives aggregate counts
from those per-note results rather than trusting the client's numbers.

More detail is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## API

| Method | Path | What it does |
|---|---|---|
| `POST` | `/api/auth/register` | Create an account, returns a JWT |
| `POST` | `/api/auth/login` | Sign in, returns a JWT |
| `GET` | `/api/auth/me` | Current user |
| `GET` | `/api/melodies` | Practice melodies with parsed notes |
| `GET` | `/api/melodies/{slug}` | One melody |
| `POST` | `/api/takes` | Save a scored take; returns personal-best flag and streak |
| `GET` | `/api/takes` | Your takes, newest first (`?melody=&limit=&offset=`) |
| `GET` | `/api/takes/{id}` | One take with per-note results |
| `DELETE` | `/api/takes/{id}` | Delete a take |
| `GET` | `/api/progress/summary` | Total takes, current and longest streak, PBs per melody |
| `GET` | `/api/progress/history` | Score trend for one melody / mode / instrument / phrase |
| `GET` | `/api/progress/weak-notes` | Which scale degrees go wrong most across recent takes |
| `GET` | `/api/health` | Liveness and DB check |

Streaks roll over at the user's own midnight: the browser sends its time zone in an `X-Timezone` header.

## Development

```bash
make test      # pytest (SQLite in memory)
make lint      # ruff
make revision m="describe change"   # new Alembic migration from model changes
```

CI runs lint and the full test suite against both SQLite and PostgreSQL, checks that the migrations match the
models (`alembic check`), and builds the Docker image.

## Configuration

All settings are environment variables prefixed with `SWARAI_` (see `.env.example`):

| Variable | Default | Notes |
|---|---|---|
| `SWARAI_DATABASE_URL` | `sqlite:///./swarai.db` | e.g. `postgresql+psycopg://user:pass@host/db` |
| `SWARAI_JWT_SECRET` | dev value | **Required** in production (32+ chars); the app refuses to start without it |
| `SWARAI_ENVIRONMENT` | `development` | `production` enables the secret check |
| `SWARAI_ACCESS_TOKEN_MINUTES` | `10080` (7 days) | |
| `SWARAI_FRONTEND_DIR` | unset | When set, the API serves the web app at `/` |
| `SWARAI_CORS_ORIGINS` | localhost:8000 | JSON list; only needed for a separately hosted frontend |

## Roadmap

- Rate limiting on auth endpoints (e.g. Redis-backed) and refresh tokens
- Teacher accounts: assign melodies to students and review their takes
- Custom melodies uploaded by users (the `spec` format and parser are already shared)
- Move pitch detection into an `AudioWorklet` for steadier timing on slow devices

## License

MIT
