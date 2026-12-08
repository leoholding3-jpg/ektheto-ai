# Media validation, feedback and diagnostic reports

## Media uploads

`POST /api/analyze-audio` and `POST /api/analyze-video` keep the existing consent and upload-size limits. The API writes each bounded upload to the private `.media-tmp/` directory, validates its signature and codec with `ffprobe`, and removes that temporary file. It never trusts the extension or client MIME type. Valid responses include `tipo`, `detecao`, `confianca`, and `media_validation` (`valido`, `tipo`, `mimeType`, `codecDetetado`, `codecSuportado`). A missing `ffprobe` fails closed with HTTP 503 `verificador_de_codec_indisponivel`.

The browser checks `HTMLMediaElement.canPlayType` using the MIME type and codec reported by the server. This describes playback support only; it does not authenticate a file. Server decoder support is the gate for analysis.

## Feedback

Users can submit optional mobile/accessibility and usability feedback from Settings. The API accepts only an area, optional 1–5 rating, message (up to 2,000 characters), and explicit consent. It does not collect names, email addresses, IP addresses, or media. Messages are encrypted at rest using the existing `DATA_ENCRYPTION_KEY` encryption type. The schema migration is `0004_user_feedback`; apply it with `python -m alembic upgrade head` before deployment. The database and encryption key must both be available for submission.

An integration key with the `feedback:read` scope can read `/api/admin/feedback`. An integration key with `bugs:read` can read `/api/admin/bugs`. Bug diagnostics are sanitized and held in a bounded in-memory queue (maximum 500 records); they reset on process restart and are not a persistent incident archive. Do not include media or raw user text in diagnostics.

## Detector status

`detector_quantico_media.py` is not present in the project root. The supplied attachment uses randomly initialized quantum classification heads and generic labels rather than trained deepfake/authentic classes. It cannot currently support a trustworthy `detecao` or `confianca` result and is intentionally not loaded or called. Audio/video endpoints continue to use the existing EKTHETO analysis path, and return an unavailable state if its verified local model/runtime is missing.

## Netlify

`netlify.toml` only publishes the static `frontend/` directory. The frontend API base URL is configured separately; Netlify configuration does not receive media or add an analysis provider.
