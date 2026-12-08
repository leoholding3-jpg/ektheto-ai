# Ektheto readiness report

## Current state

The repository contains a FastAPI API, a static PWA, and a Django ASGI admin
and intelligence service. Investigation records use the configured Fernet key;
partner APIs use scoped API keys. The browser stores its analysis history in the
current session and uploaded media is not persisted by the application.

Media analysis is experimental. `LOCAL_MEDIA_MODE=local` or `auto` uses only
the local path and fails closed if its runtime or verified model weights are
missing. The image ONNX weights are third-party and checksum-pinned. The audio
weights currently have no configured checksums, so the local audio detector
cannot safely load them. Video samples frames locally with ffmpeg and does not
detect facial manipulation or audio. Sightengine is available only when
`LOCAL_MEDIA_MODE=sightengine` is explicitly selected and its credentials and
plan support the requested analysis. Gemini image observations and OpenAI
audio transcription are separate opt-in requests.

The reviewed EKTHETO-owned neural model is currently limited to text and link
signals. EKTHETO does not yet own or train a deepfake image, video, or audio
detector.

## Deployment status

No Netlify site, Render deployment, custom domain, Cloudflare configuration,
or GitHub push was performed from this workspace. `netlify.toml` publishes
`frontend/`; `render.yaml` defines the API service and requires its secret
values, including a persistent `DATABASE_URL`, to be configured in Render.
The repository does not provision a PostgreSQL database. The Render service is
configured for the free plan and may sleep.

The local `.env` was not edited and secret values were not included in this
report.

## Release requirements

1. Publish the frontend and backend, then confirm the configured API URL and
   allowed CORS origin match.
2. Configure a persistent PostgreSQL database, run both Alembic and Django
   migrations, and set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
   `API_KEY_SALT`, and `DATA_ENCRYPTION_KEY` in the host's secret manager.
3. Confirm the health endpoint reports database status and media readiness
   accurately on the deployed instance.
4. If provider checks are enabled, configure credentials and explicitly select
   the provider mode. Exercise each provider only with consented test media.
5. Review storage retention, backups, per-partner quotas, logging, and
   monitoring before production use.
6. Run production smoke tests after deployment and review the results.

## Local verification

- Backend suite: 86 tests passed during the current audit.
- Frontend JavaScript syntax checks passed.
- Django's installed management checks could not run in this Windows
  environment because Django is not installed in the active Python runtime.
- No live deployment, external provider request, or real-media detector test
  was performed.
