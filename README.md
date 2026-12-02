# Ascent

Ascent is a day planner where you finish each block of your day by taking a photo instead of ticking a box, and your own AI assistant can build and rearrange the plan.

Live demo: https://ascent-qoce.onrender.com. It runs on a free hosting tier, so the first load after a quiet spell can take up to a minute. Create an account with any email and password to try it. There is no shared demo login.

![Today page showing three score rings, water bottles and a list of time blocks, with the first finished block showing its photo](docs/images/today-desktop.png)

*The Today page: the day's blocks, the score rings and water.*

## What makes it different

Photo proof. Every block asks for a photo when you finish it. You can turn that off for a task, a commute for example, and Ascent remembers the choice for that task name on later days. The photos feed the recap: Day Playback steps through the day's photos in order, and a block titled "Firefly ..." also goes into a memory jar that brings back a random saved moment later.

Planning with your own assistant. Ascent never calls an AI model. You use the assistant you already have, in one of two ways. Copy the planning prompt into any chat assistant, answer its questions, and upload the CSV it produces. Or connect an assistant that supports MCP, and it reads and edits your plan directly with a token you create in the app.

## Screenshots

![Phone recording of a block being finished: the page scrolls to Lunch, the camera takes a photo of a bowl of noodles, and Lunch turns done with the photo attached while the score rises](docs/images/complete-with-photo.gif)

*Finishing a block by taking a photo.*

| ![Fireflies page with a form for adding a memory with photos or videos, and a card showing a bowling alley photo](docs/images/fireflies-phone.png) | ![Memory jar with glowing dots for each saved moment and a campus sunset photo pulled out below it](docs/images/jar-phone.png) |
|:-:|:-:|
| Saved moments, with photos, videos and captions. | The jar, with one memory pulled out. |

| ![Day playback showing a full-screen photo of a leaf-covered trail, segmented progress bars across the top and the block's time and title below](docs/images/playback-phone.png) | ![End of the playback showing the day's score, blocks done and water, with a reflection form filled in with mood, energy and short notes](docs/images/reflection-phone.png) |
|:-:|:-:|
| Day Playback steps through the day's photos. | The last slide: the day's totals and a short reflection. |

![Connect AI page showing a new access token and the Claude Code setup command, with two connections listed below](docs/images/connect-ai-desktop.png)

*Creating an access token and copying the setup for an assistant. The token shown is a placeholder.*

## How it works

1. Create an account with an email and a password.
2. Plan the day: add blocks by hand, import a CSV, or use Plan with AI.
3. Tap a block to finish it. Ascent opens its own camera: a photo with the back camera, then optionally a selfie after a two second countdown, combined into one picture. Blocks marked as not needing a photo finish with a tap.
4. The day's score and the Body, Mind and Life rings update as blocks are finished. Skipped blocks are left out of the score, so changing plans does not lower it.
5. Log water in quarter bottles, and save moments as Fireflies, with photos or videos and a caption. Open the jar to bring one back.
6. In the evening, play back the day's photos and write a short reflection. Progress shows a streak, 7 and 30 day averages and a 30 day chart.

The app installs from the browser as a PWA: Add to Home Screen in Safari, or Install app in Chrome.

## Tech stack

| Area | What it uses |
|---|---|
| Frontend | React 19, TypeScript, Vite, React Router, Vitest |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Database | PostgreSQL |
| Photo storage | Local disk in development, any S3-compatible bucket in production (Supabase Storage) |
| Auth | argon2 password hashes, server-side sessions in an HttpOnly cookie, hashed personal access tokens for MCP |
| Assistant access | An MCP server at `/mcp`, built on the official MCP Python SDK |
| Hosting | One Docker container on Render, with Supabase for Postgres and photo storage |
| CI | GitHub Actions |

## Architecture

```
 Browser (React app, installed PWA)        AI assistant (Claude Code, ...)
            |  session cookie                        |  Bearer token
            v                                        v
      +------------------- one container -------------------+
      |  FastAPI:   /api/*          /mcp        built React   |
      |             both call the same services               |
      +------------------+---------------+-------------------+
                         |               |
                    PostgreSQL     photo storage
                                   (local disk or S3 bucket)
```

One container serves the React app, the API and `/mcp` from a single origin. The session cookie is `SameSite=Lax`, which browsers do not send on cross-site requests, and Safari also blocks third-party cookies, so a frontend and an API on different sites could not keep a login. Serving everything from one origin avoids the problem, and the same container needs no CORS configuration in production. The Dockerfile builds the React app in a Node stage, then runs `alembic upgrade head` and uvicorn in a Python stage.

The boundaries inside the backend:

- Routes and MCP tools do their lookups through `backend/app/services`, and every query there filters by the signed-in user. The ownership check exists once, so both entry points inherit it.
- `backend/app/scoring` takes plain data and imports nothing from the database or the web layer, so the scoring rules are tested on their own.
- Photos go through a small storage interface with two implementations, local disk and S3-compatible storage, chosen by `STORAGE_BACKEND`. Changing provider is a configuration change.
- Photos are read through the API rather than public bucket URLs, so ownership is checked on every read.

More detail is in [docs/design.md](docs/design.md), and the Render and Supabase setup is in [docs/deploy.md](docs/deploy.md).

## Security

- Passwords are stored as argon2 hashes.
- Logging in creates a random token in an HttpOnly cookie, `Secure` in production. The server stores only its SHA-256 hash and an expiry (30 days), so a copy of the database does not contain working sessions, and logging out deletes the row.
- Every query is scoped to the signed-in user. Asking for another user's block, firefly, photo or token returns 404, the same as a missing one.
- Photos are served only through the API, after the ownership check. Uploads are checked for type (JPEG, PNG or WebP, up to 10 MB; MP4, MOV or WebM up to 45 MB for fireflies).
- Login gives the same error for an unknown email and a wrong password.
- Access tokens for MCP are `asc_` plus 32 random bytes, shown once. Only a SHA-256 hash is stored, with a short prefix for display, and revoking a token deletes it.

Not done yet: there is no rate limiting on login attempts, and access tokens do not expire and have no scopes, so a token can use all 11 MCP tools until it is revoked.

## Using Ascent with an AI assistant

### Planning prompt and CSV

Open Plan with AI on the Today page. It offers the planning prompt to copy or download (the file is [frontend/public/ascent-planner-prompt.md](frontend/public/ascent-planner-prompt.md)). Paste it into any chat assistant. The assistant asks about your routine, plans the day with you, and gives back a CSV file once you approve. Upload that file in the same panel.

| Column | Meaning |
|---|---|
| `date` | `YYYY-MM-DD` |
| `start_time`, `end_time` | 24-hour `HH:MM`. A missing end time becomes 30 minutes. |
| `title` | Required |
| `category` | One of `school`, `work`, `career`, `gym`, `health`, `nutrition`, `rest`, `social`, `life`, `admin`, `travel`, `other`. Each maps to a ring. |
| `notes` | Optional |
| `reminder_minutes` | Accepted and ignored for now |
| `proof_type` | `none` or `optional_photo`: no photo needed. Anything else, or blank: a photo is asked for. |
| `is_optional` | `true` or `false`. Optional blocks count toward the score only when finished. |

- A block whose title starts with "Firefly" is saved to the jar when it is finished with a photo.
- A row dated after the first date in the file that starts before 04:00 counts toward the previous day, so a 00:30 study block stays on the night it belongs to.
- Importing replaces the day's unfinished blocks and keeps finished ones. Rows with no usable date, start time or title are skipped, and other problems are corrected and reported as warnings.
- The importer also accepts text copied from a chat reply, with surrounding prose and code fences.

### MCP

Create a token on the AI tab and run the setup for your client. The server is at `/mcp`, and authentication is a personal access token sent as a Bearer header. Ascent does not support OAuth, so assistants that only connect through OAuth, such as web-based connectors, cannot use it.

Claude Code (the one client I have tested):

```bash
claude mcp add --scope user --transport http ascent https://ascent-qoce.onrender.com/mcp --header "Authorization: Bearer YOUR_TOKEN"
```

If the `claude` command is not installed, run the same thing as `npx -y @anthropic-ai/claude-code mcp add ...`. Start a new session afterwards, because servers load when a session starts.

Cursor, in `~/.cursor/mcp.json`. This is the documented `url` and `headers` format, and I have not run it in Cursor:

```json
{
  "mcpServers": {
    "ascent": {
      "url": "https://ascent-qoce.onrender.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_TOKEN" }
    }
  }
}
```

Claude Desktop, through `mcp-remote`, in `claude_desktop_config.json` (Settings, Developer, Edit Config). Untested. The token goes in an environment variable because `mcp-remote` documents a bug with spaces in `args` on Windows, and it keeps the token out of the process list:

```json
{
  "mcpServers": {
    "ascent": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://ascent-qoce.onrender.com/mcp", "--header", "Authorization:${ASCENT_AUTH}"],
      "env": { "ASCENT_AUTH": "Bearer YOUR_TOKEN" }
    }
  }
}
```

There is no tool for finishing a block. An assistant can plan and rearrange, but only a photo in the app marks a block done.

| Tool | What it does |
|---|---|
| `get_day` | A day's blocks, score and water |
| `get_week` | Score and blocks done for the 7 days ending on a date |
| `add_blocks` | Add blocks to a day without touching existing ones |
| `replace_day` | Replace a day's unfinished blocks with a new plan; finished blocks stay |
| `update_block` | Change a block's title, time, notes or optional flag |
| `shift_day` | Move a day's planned blocks from a given time by some minutes, for running late |
| `skip_block` | Skip a block, which leaves it out of the score |
| `delete_block` | Delete a block |
| `log_water` | Log water in quarter bottles |
| `list_fireflies` | List saved memories, newest first |
| `pull_from_jar` | A random saved memory |

## Running locally

You need Python 3.12 or newer, Node 24 and PostgreSQL.

```bash
git clone https://github.com/adityasharma-07/ascent.git
cd ascent
cp .env.example .env
createdb ascent
createdb ascent_test
```

Backend, at http://localhost:8000 (API docs at `/docs`):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend, in a second terminal, at http://localhost:5173:

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` and `/mcp` to the backend, so the browser sees one origin. Uploaded photos are written to `uploads/` in the repo root.

Settings come from `.env` in the repo root, and real environment variables override it.

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://localhost:5432/ascent` | Main database. `postgres://` URLs from hosts are accepted. |
| `TEST_DATABASE_URL` | `postgresql+psycopg://localhost:5432/ascent_test` | Database used by pytest, wiped every run |
| `FRONTEND_URL` | `http://localhost:5173` | Origin allowed through CORS |
| `STORAGE_BACKEND` | `local` | `local` or `s3` |
| `UPLOAD_DIR` | `uploads` | Where the local backend writes photos |
| `S3_ENDPOINT_URL`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | empty, `us-east-1` for the region | S3-compatible storage, used when `STORAGE_BACKEND=s3` |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS so the session cookie is marked Secure |
| `SESSION_DAYS` | `30` | Session lifetime |
| `MAX_PHOTO_BYTES`, `MAX_VIDEO_BYTES` | 10 MB, 45 MB | Upload limits |
| `SERVE_FRONTEND`, `FRONTEND_DIST` | `false`, `frontend/dist` | Serve the built React app from the API, as the Docker image does |
| `VITE_API_BASE_URL` | empty | Frontend only; leave empty so the dev proxy is used |

## Testing and CI

Backend tests run against a real PostgreSQL database, `ascent_test`, whose tables are created and dropped each run:

```bash
cd backend
pytest
ruff check .
ruff format --check .
alembic check
```

`alembic check` fails if the models and the migrations disagree. The tests cover the API through FastAPI's test client, including a second user trying to reach the first user's blocks, photos and tokens, the scoring rules, the CSV importer, the storage backends with a fake S3 client, and the MCP server driven by the official MCP client over HTTP.

Frontend:

```bash
cd frontend
npm test
npm run typecheck
npm run format:check
npm run build
```

Vitest covers the time helpers, image scaling, the water bottles and the generated MCP setup.

GitHub Actions runs three jobs on every pull request and push to main. The backend job runs lint, the format check, the migration check and pytest on Python 3.12 and 3.13 against a Postgres 17 service. The frontend job runs the format check, type check, tests and build on Node 24. The Docker job builds the image, starts it, and checks that it serves the app and the API.

## Roadmap

- Rate limiting on login
- Token expiry and read-only scopes for MCP
- OAuth for MCP, so web-based assistants can connect
- Reminders when a block starts
- Usage analytics
