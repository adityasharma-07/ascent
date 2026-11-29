# Design

## Goals for v1

1. Accounts, with each person seeing only their own data.
2. Plan a day by adding blocks or importing a CSV.
3. Today view: timeline, now and next, complete a block with a photo. Every
   block asks for a photo unless that task has been opted out.
4. Daily score with Body, Mind and Life rings, plus water.
5. Fireflies: saved moments with photos, and a jar that resurfaces one.
6. A nightly recap of the day's photos.
7. "Plan my day": describe the day in words and an LLM creates the blocks.

Out of scope for now: native apps, health data, video, anything social.

## Decisions

**Sessions over JWTs.** Logging out or changing a password has to end a
session immediately. A random token in an HttpOnly cookie, with only its
SHA-256 stored, makes that a single row delete. JWTs would need a denylist to
do the same.

**Ownership in the service layer.** Every query in `app/services/blocks.py`
filters by `user_id`, and a block that belongs to someone else returns 404
rather than 403 so ids can't be probed. `tests/test_blocks.py` checks this.

**Minutes, not timestamps, for blocks.** A plan is a day of clock times.
Storing minutes from midnight keeps time zones out of it, and blocks after
midnight go above 1440 so a late study session stays on the right day.

**The jar avoids recent repeats on the server.** The client sends the ids it
showed last (up to five) and the server picks randomly among the rest. When
everything has been seen it allows repeats, but never the one shown last.
Keeping the rule server-side means it's tested in one place.

**Scoring is a separate module.** `app/scoring` takes plain dataclasses and
has no database access, so the rules are tested without fixtures.

## Data model

| table | columns |
|---|---|
| users | id, email, display_name, password_hash, created_at |
| sessions | token_hash, user_id, created_at, expires_at |
| blocks | id, user_id, day, title, category, start_min, end_min, notes, is_optional, needs_photo, state, photo_id, completed_at, source |
| photos | id, user_id, storage_key, content_type, created_at |
| water_logs | id, user_id, day, logged_at |
| photo_opt_outs | user_id, task_key |
| fireflies | id, user_id, day, title, caption, is_favorite, created_at |
| firefly_photos | firefly_id, photo_id, sort_index |

## Scoring

Each block counts 10 points. Optional blocks count only once done, and skipped
blocks are left out. Water is one more 10-point unit, earned in proportion to
quarters logged out of 12. The score is earned over available, times 100.

Rings use the same ratio per group: Body is gym, health, nutrition and water;
Mind is school and work; Life is social, life and other.

## Known weak spots

- Photos are stored on local disk, which won't survive a redeploy on most
  hosts. They need to move to object storage before real use.
- No rate limiting on login.
- The opt-out key is the lowercased title, so renaming a task loses the choice.
