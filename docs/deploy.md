# Deploying

The app runs as one Docker container: FastAPI serves the API and the built
frontend from the same origin. It needs a Postgres database and an
S3-compatible bucket for photos.

The setup below uses free tiers: Render for the container and Supabase for
both Postgres and photo storage.

## Supabase

1. Create a project.
2. Database: Connect, then copy the **Session pooler** connection string
   (Render can't reach the direct connection, which is IPv6 only). Put your
   database password into it.
3. Storage: create a private bucket named `photos`.
4. Storage, S3 connection: copy the endpoint and region, then create an access
   key and copy the key id and secret.

## Render

1. New, then Blueprint, and pick this repository. It reads `render.yaml`.
2. Fill in the values it asks for:

| variable | value |
|---|---|
| DATABASE_URL | the session pooler string |
| S3_ENDPOINT_URL | the Supabase S3 endpoint |
| S3_REGION | the Supabase region |
| S3_BUCKET | `photos` |
| S3_ACCESS_KEY_ID | the access key id |
| S3_SECRET_ACCESS_KEY | the secret |

3. Deploy. Migrations run when the container starts.

The free web service sleeps after 15 minutes without traffic, so the first
visit after a quiet spell takes about a minute. The paid tier removes that.
