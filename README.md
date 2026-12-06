# Ektheto

Ektheto is a FastAPI application with a lightweight static/PWA frontend for
investigating suspicious images. The current flow provides image analysis,
optional Gemini observations, a live-on-open market-news search, session-only
alert and video-link lists, a Gemini headline synthesis, and a manual map.

## Architecture and current scope

- `frontend/`: static PWA, deployable to Netlify or served by FastAPI
- `backend/app/`: API, image analysis, EXIF summary, news and image-source search
- `netlify.toml`: publishes `frontend/` as a static Netlify site
- `render.yaml`: Render web-service configuration for the FastAPI backend
- `Dockerfile`: optional container deployment

The FastAPI backend already runs on Linux through Render and the Linux-based
Docker image. The PWA is browser-based, so it does not need a separate Linux
desktop build. The Linux CI workflow checks the backend on Python 3.12 and
3.13 and validates the frontend JavaScript.

### Optional local AI models

Ektheto currently uses Sightengine for image and deepfake scores and can use
Gemini for optional visual observations. These services require their own API
credentials. There is no local model bundled with the application: model
weights are large, require a separate runtime, and can give unreliable results
on manipulated or unfamiliar media. A score is an indicator for investigation,
not proof that an image is authentic or fake. Do not download a collection of
unvalidated models into the repository.

For local experiments, use a separate Python 3.11 or 3.12 environment and
select a specific, documented model and license before downloading its weights.
Keep weights outside Git (for example in a local model cache); do not upload
private investigation images to an external model service without authorization.
The current backend does not load local model weights automatically.

### C++ development tools

The API is written in Python and the frontend is JavaScript; C++ is not needed
to run Ektheto. The dev container installs Clang and CMake for optional native
experiments. On Linux, install equivalent tools with `sudo apt install build-essential cmake`.
On Windows, install Visual Studio Build Tools with the C++ workload or LLVM and
CMake if you plan to build a native component. “C+” is not a separate language
or compiler; C++ is the usual name.

### Linux development

Use the repository's dev container for an isolated Linux environment with
Python, C++, and CMake. Alternatively, on a machine where WSL is available,
install Ubuntu using `wsl --install -d Ubuntu`, then follow the Linux steps
below. WSL distribution installation requires administrator approval and a
restart on some Windows installations; it cannot be completed from the app's
restricted shell.

## Investigation database and learning workflow

Ektheto records investigations, evidence, reviews, and model versions in SQL.
It uses SQLite locally by default; set `DATABASE_URL` to a managed PostgreSQL
database before deployment. The database foundation attributes newly created
investigations to the configured founder, `Leopoldino Pinto Alfredo`.

Investigation titles, summaries, jurisdiction, evidence text and source details,
and review rationale/reviewer are encrypted at the application layer with
Fernet before database writes. Configure `DATA_ENCRYPTION_KEY` using a generated
Fernet key; keep it in the hosting secret store, separate from database backups.
Legacy rows remain plaintext until migrated with `scripts/encrypt_existing_data.py`
after a backup. The image/audio upload flow does not retain originals, but sends
them to configured third-party analysis providers as described above; database
encryption does not change provider handling or replace transport encryption.
Generate a key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`, set it as `DATA_ENCRYPTION_KEY`, and run `alembic upgrade head` before starting the updated app. Back up the database, then run `python scripts/encrypt_existing_data.py` and review the count before applying with `--apply`.

The compact text-risk neural network represents text and URLs with 512 hashed
features and a 32-unit hidden layer. It trains only when there are at least 30
human-verified examples from both classes, then creates a **candidate** model.
Every ten additional verified reviews can create another candidate. Candidates
never replace the active model on their own: an authorised reviewer must assess
the model and approve it through the API. This protects investigations from
unreviewed labels and preserves a record of the version and training size.

The current neural model is for reviewed text and links. Image/video deepfake
assessment continues through the configured analysis provider until a separate
local visual model has been evaluated and integrated.

Audio investigations can use the optional Gemini integration to transcribe
and summarize WAV, MP3, FLAC, AIFF, AAC, and OGG files up to 14 MB. The user
must explicitly consent before the backend sends audio to Google. This is a
transcription and claim-extraction aid, not synthetic-voice detection or an
authenticity verdict. Human-reviewed audio transcripts can be submitted as
`kind: "audio"` evidence and are eligible for the Ektheto reviewed-text
candidate model; original audio is not used as model training input.

The Ektheto-owned model is an early, auditable text-risk classifier trained
only on human-verified examples. It is not yet a multimodal foundation model
or a forensic audio/image detector. Candidate versions remain inactive until
independent evaluation and reviewer approval.

### Local PostgreSQL and API keys

The local WSL environment uses PostgreSQL database `ektheto` with the Unix user
`zua_zua`. Its local override is in `.env.database`, which is ignored by Git.
The initial schema is recorded in Alembic as `0001_initial_schema`; apply new
migrations with `alembic upgrade head`.

All investigation and model endpoints require an API key when
`API_AUTH_REQUIRED=true`. Send it in `X-API-Key` or as a Bearer token. Create
an integration key with:

```bash
python scripts/create_api_key.py integration-name
```

The printed key is shown once only; store it in the receiving application's
secret manager. Ektheto saves a salted hash, its prefix, scopes, and usage time.
Use the `/api/v1` forms of the investigation and model endpoints for external
integrations.

## Local development

```powershell
python -m pip install -r requirements.txt
copy .env.example .env
# Set Sightengine credentials for live image analysis
python manage.py migrate
python -m uvicorn backend.django_project.asgi:application --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. Configure credentials only in `.env` or the
hosting provider's secret settings; never commit populated secrets.

Django owns `/admin/` and `/api/intelligence/v1/`; FastAPI routes remain
available through the shared ASGI entrypoint while the migration continues.
Create an admin user with `python manage.py createsuperuser`. Daily fact
collection is not scheduled until a persistent database, provider permissions,
and an approved scheduler are configured.

### Linux (Ubuntu/Debian)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Set Sightengine credentials for live image analysis
python manage.py migrate
python -m uvicorn backend.django_project.asgi:application --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The Linux CI workflow runs the test suite and
JavaScript syntax checks on every push and pull request to `main`.

## Investigation providers

- **Sightengine:** primary image-generation and optional deepfake scoring.
  Requires `SIGHTENGINE_USER` and `SIGHTENGINE_SECRET`.
- **Gemini:** optional visual description and investigation prompts. The user
  must opt in before the image is sent to Google. Requires `GEMINI_API_KEY`;
  `GEMINI_MODEL` is optional.
- **Image metadata:** EXIF is read by the backend. GPS coordinates are never
  returned; the UI only indicates whether GPS metadata exists. Metadata may be
  missing, edited, or forged and is not proof of authenticity.
- **Wikimedia Commons:** free, no-key text search for related media. The
  image itself is not sent. This is not reverse-image search and does not
  establish that a result is the same image.
- **News:** the backend aggregates public RSS feeds from Euronews, BBC News, UN News (Portuguese), Africanews, Le Monde Africa, NPR, and Google News. Headlines retain their publication names and links to original reports; this works without API keys. Each source has an independent timeout and status, so one unavailable outlet does not stop the feed.
- **News AI:** OpenAI Responses API is the primary headline synthesizer when `OPENAI_API_KEY` is configured; Gemini is the fallback model when OpenAI is not configured. The model receives the search query and supplied headline metadata, not full article pages. Its synthesis is not independent fact checking and source links remain visible for readers to inspect.
- **News caching:** the backend keeps a per-process in-memory cache controlled by `NEWS_CACHE_TTL` (default 300 seconds), runs feeds concurrently with bounded timeouts, and temporarily opens a circuit after repeated failures. The browser keeps recent public headline results locally for quick display, refreshes automatically every 15 minutes while the news page is open, and offers a manual refresh button. Backend cache is not persistent across process restarts.

The news page loads automatically after the first-use tutorial. The tutorial completion choice is saved locally, so later openings go directly to the news page. RSS feeds require no API keys.

The news search is executed by the backend. It sends only the query and country to public RSS sources; no image is uploaded by that search.


## Netlify frontend and Render API

The selected frontend address is `https://ektheto.netlify.app`, subject to
availability in the Netlify account. `netlify.toml` publishes the `frontend/`
directory without a build step. Create the Netlify site from the GitHub
repository and confirm the publish directory is `frontend`.

The FastAPI backend runs as a separate Render service.
`frontend/config.js` points deployed frontends to
`https://ektheto-api.onrender.com` and keeps the API same-origin for local
development. Update that URL if the Render service address changes. The
Render `CORS_ORIGINS` setting includes `https://ektheto.netlify.app`; change
it if Netlify assigns a different URL.

`render.yaml` uses Render's **Free** web-service plan for preview/testing.
Free services can sleep when idle and cold-start slowly, so this is not a
reliable production plan. Netlify's subdomain is free if available; a custom
`.com` domain must be registered and paid for separately. Netlify builds from
the connected GitHub branch when changes are pushed.

To diagnose the live connection after a deployment, run **Production smoke
check** from the repository's GitHub Actions tab. It checks Render health,
presence of the Sightengine configuration, Netlify CORS, and the frontend API
URL. It does not expose credentials or call Sightengine; credential validity
still requires a real analysis request.

Free hosting does not make third-party analysis free: check the current usage
limits and billing terms for Sightengine, Gemini and optional news providers.

## API

- `GET /api/health`
- `POST /api/investigations` — create an investigation record
- `GET /api/investigations` and `GET /api/investigations/{id}`
- `POST /api/investigations/{id}/evidence` — add text, link, image, video or document evidence
- `POST /api/evidence/{id}/reviews` — submit a reviewer verdict; verified verdicts feed candidate training
- `GET /api/models` and `POST /api/models/{id}/approve`
- `POST /api/analyze` — multipart `file`, optional `use_gemini`, `language`
- `POST /api/investigation/sources` — JSON `{ "query": "...", "pais": "ao", "limite": 3 }`
- `POST /api/news/search`
- `GET /api/news/sources/status` — status e histórico recente dos fornecedores de notícias
- `POST /api/news/diagnostics` — diagnóstico limitado de DNS, TCP, TLS, HTTP e leitura dos feeds públicos; cacheado por 30 segundos
- `POST /api/news/insights` — opt-in Gemini synthesis of supplied headlines; this does not train the model
- `GET /api/news/tools`
- `POST /api/news/tools/execute`
- `GET /api/docs`

The navigation also includes **EKTHETO Pro**, a presentation of proposed
subscription, API-usage and institutional-license revenue. It is not a payment
flow. News results are fetched when the market-news section is opened; the
application does not yet run a scheduled ingestion worker or persistent push
notifications. See [the staged platform plan](docs/plano-plataforma.md).

Image uploads are limited to 100 MB and 50 megapixels. The analysis provider
may receive an optimized temporary image. API failures are registered in
application logs with request IDs; the system does not automatically repair
code or persist an issue database.

The partner API uses `/api/v1`, mandatory API keys and per-function scopes.
See [the partner integration guide](docs/api-integracao.md) for key creation,
permissions, endpoints and deployment requirements.
The staged data and product plan is in [docs/plano-plataforma.md](docs/plano-plataforma.md).

## Validation

```powershell
python -m pip install pytest
python -m pytest tests -v
node --check frontend/app.js
node --check frontend/config.js
git diff --check
```
