# Ascent

A day planner where each block of the day is finished with a photo, so the
plan doubles as a record of what actually happened. Moments worth keeping can
be saved as fireflies, and a jar brings a random one back later. It started as an iOS app I
built for myself; this is the web version, so family and friends can use it on
any phone or laptop.

## How it's put together

- `backend/app/api`: FastAPI routes for auth, blocks, days, photos and
  fireflies (saved moments, plus the jar that resurfaces a random one).
- `backend/app/services`: queries and rules shared by the routes, including
  the CSV importer. Every query is filtered by the logged-in user.
- `backend/app/scoring`: the day score and rings. Plain Python with no
  database access.
- `backend/app/models`: SQLAlchemy models; migrations live in `backend/alembic`.
- `frontend/src`: React + TypeScript (Vite). `services/api.ts` is the only
  place that calls the backend.

Design notes and the scoring rules are in [docs/design.md](docs/design.md).

## Running it

Needs Python 3.12+, Node 24+ and PostgreSQL.

```bash
cp .env.example .env
createdb ascent
createdb ascent_test

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. To try it on a phone, use your computer's local IP
address instead of localhost while on the same Wi-Fi.

In production the app is an installable PWA: Add to Home Screen on iPhone, or
Install app in Chrome on Android. A service worker (`frontend/public/sw.js`,
registered only in production builds) caches the app's own files so it opens
instantly and shows an offline screen without a connection. API calls and
photos always go to the network.

## Tests

```bash
cd backend && pytest
cd frontend && npm test
```

CI runs these plus linting, formatting, type checks, a migration check and the
production build on every pull request.

## Deploying

One Docker container serves the API and the built frontend. See
[docs/deploy.md](docs/deploy.md) for the Render and Supabase setup.

## Planning with an AI assistant

Ascent ships a planning prompt (`frontend/public/ascent-planner-prompt.md`)
that users copy or download from the Plan with AI panel and paste into any AI
assistant. The assistant asks about their routine, helps plan the day, and
gives back a CSV file that is uploaded in the same panel. The importer also
copes with a CSV pasted from a chat, code fences and all, so a file saved
that way still imports. A backend test imports the prompt's example CSV, so the prompt and
the importer can't drift apart.

## MCP server

Ascent is also an MCP server at `/mcp`, so assistants like Claude Code, Cursor
and Claude Desktop can read and edit a user's plan directly. Users create a
personal access token on the Connect AI page, which also shows the setup for
each client. The tools (`backend/app/mcp_server.py`) call the same service
functions as the REST API. There's deliberately no tool for completing a
block: that still takes a photo in the app.

## CSV plans

```
date,start_time,end_time,title,category,notes,reminder_minutes,proof_type,is_optional
2026-11-26,16:15,16:30,Study block,school,Phone away,5,checkin,false
```

- Categories: school, work, career, gym, health, nutrition, rest, social,
  life, admin, travel, other.
- `proof_type` of `none` or `optional_photo` means the block can be finished
  without a photo; anything else asks for one.
- Blocks whose title starts with "Firefly" are saved to the jar when finished
  with a photo.
- Rows before 4am on the following day count toward the night before.
- `reminder_minutes` is accepted but not used yet.
