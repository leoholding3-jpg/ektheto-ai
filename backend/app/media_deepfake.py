"""Sightengine deepfake and AI-generated media checks."""

from __future__ import annotations

import ipaddress
import math
from typing import Any
from urllib.parse import urlparse

import httpx

from .http_client import system_ssl_context

IMAGE_URL = "https://api.sightengine.com/1.0/check.json"
AUDIO_URL = "https://api.sightengine.com/1.0/audio/check.json"
VIDEO_URL = "https://api.sightengine.com/1.0/video/check-sync.json"


class MediaDeepfakeError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _json_response(response: httpx.Response) -> dict[str, Any]:
    if response.status_code == 429:
        raise MediaDeepfakeError(429, "sightengine_rate_limit")
    if response.status_code in {401, 403}:
        raise MediaDeepfakeError(503, "sightengine_credentials_or_plan")
    if response.status_code >= 500:
        raise MediaDeepfakeError(503, "sightengine_unavailable")
    if response.status_code >= 400:
        raise MediaDeepfakeError(422, "sightengine_rejected_media")
    try:
        payload = response.json()
    except ValueError as exc:
        raise MediaDeepfakeError(502, "sightengine_invalid_response") from exc
    if not isinstance(payload, dict) or payload.get("status") != "success":
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        message = str(error.get("code", "")) if isinstance(error, dict) else ""
        if message in {"missing_model", "model_not_available", "model_not_in_plan"}:
            raise MediaDeepfakeError(503, "sightengine_model_unavailable")
        raise MediaDeepfakeError(422, "sightengine_rejected_media")
    return payload


def _score(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    score = float(value)
    return score if math.isfinite(score) and 0 <= score <= 1 else None


def _provider_error(exc: Exception) -> MediaDeepfakeError:
    if isinstance(exc, MediaDeepfakeError):
        return exc
    if isinstance(exc, httpx.TimeoutException):
        return MediaDeepfakeError(504, "sightengine_timeout")
    if isinstance(exc, httpx.RequestError):
        return MediaDeepfakeError(502, "sightengine_unavailable")
    return MediaDeepfakeError(502, "sightengine_invalid_response")


def _client(timeout: float) -> httpx.Client:
    return httpx.Client(timeout=timeout, verify=system_ssl_context(), trust_env=False)


def analyze_speech_deepfake(audio: bytes, api_user: str, api_secret: str) -> dict[str, Any]:
    try:
        with _client(45.0) as client:
            response = client.post(
                AUDIO_URL,
                data={"models": "ai_speech", "api_user": api_user, "api_secret": api_secret},
                files={"audio": ("audio", audio, "application/octet-stream")},
            )
        payload = _json_response(response)
        score = _score((payload.get("type") or {}).get("ai_speech"))
        if score is None:
            raise MediaDeepfakeError(502, "sightengine_invalid_response")
        return {"ai_speech_score": score, "request_id": (payload.get("request") or {}).get("id")}
    except MediaDeepfakeError:
        raise
    except Exception as exc:
        raise _provider_error(exc) from exc


def analyze_video_deepfake(video: bytes, filename: str, api_user: str, api_secret: str) -> dict[str, Any]:
    try:
        with _client(75.0) as client:
            response = client.post(
                VIDEO_URL,
                data={
                    "models": "deepfake,genai", "interval": "2",
                    "api_user": api_user, "api_secret": api_secret,
                },
                files={"media": (filename, video, "application/octet-stream")},
            )
            if response.status_code in {400, 403}:
                response = client.post(
                    VIDEO_URL,
                    data={"models": "deepfake", "interval": "2", "api_user": api_user, "api_secret": api_secret},
                    files={"media": (filename, video, "application/octet-stream")},
                )
                genai_available = False
            else:
                genai_available = True
        payload = _json_response(response)
        frames = (payload.get("data") or {}).get("frames", [])
        if not isinstance(frames, list) or not frames:
            raise MediaDeepfakeError(422, "video_no_frames")
        frame_scores = []
        for index, frame in enumerate(frames):
            if not isinstance(frame, dict):
                continue
            values = frame.get("type") or {}
            info = frame.get("info") or {}
            frame_scores.append({
                "position_seconds": _score(info.get("position")) if _score(info.get("position")) is not None else index * 2,
                "deepfake_score": _score(values.get("deepfake")),
                "ai_generated_score": _score(values.get("ai_generated")),
            })
        deepfake_scores = [frame["deepfake_score"] for frame in frame_scores if frame["deepfake_score"] is not None]
        genai_scores = [frame["ai_generated_score"] for frame in frame_scores if frame["ai_generated_score"] is not None]
        return {
            "deepfake_score": max(deepfake_scores) if deepfake_scores else None,
            "ai_generated_score": max(genai_scores) if genai_scores else None,
            "frames": frame_scores[:120],
            "frames_analyzed": len(frame_scores),
            "genai_available": genai_available and bool(genai_scores),
            "request_id": (payload.get("request") or {}).get("id"),
        }
    except MediaDeepfakeError:
        raise
    except Exception as exc:
        raise _provider_error(exc) from exc


def validate_public_image_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise MediaDeepfakeError(422, "image_url_invalid")
    hostname = parsed.hostname.rstrip(".").casefold()
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith((".local", ".internal")):
        raise MediaDeepfakeError(422, "image_url_not_public")
    try:
        address = ipaddress.ip_address(hostname)
        if not address.is_global:
            raise MediaDeepfakeError(422, "image_url_not_public")
    except ValueError:
        pass
    suffix = hostname.rsplit(".", 1)[-1]
    if "." not in hostname or not suffix.isalpha():
        raise MediaDeepfakeError(422, "image_url_invalid")
    if not any(parsed.path.casefold().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp", ".avif")):
        raise MediaDeepfakeError(422, "direct_image_url_required")
    return value.strip()


def analyze_image_url(url: str, api_user: str, api_secret: str) -> dict[str, Any]:
    safe_url = validate_public_image_url(url)
    try:
        with _client(45.0) as client:
            response = client.get(IMAGE_URL, params={
                "url": safe_url, "models": "genai,deepfake",
                "api_user": api_user, "api_secret": api_secret,
            })
        if response.status_code in {400, 403}:
            with _client(45.0) as client:
                response = client.get(IMAGE_URL, params={
                    "url": safe_url, "models": "genai",
                    "api_user": api_user, "api_secret": api_secret,
                })
            deepfake_available = False
        else:
            deepfake_available = True
        payload = _json_response(response)
        values = payload.get("type") or {}
        ai_score = _score(values.get("ai_generated"))
        deepfake_score = _score(values.get("deepfake")) if deepfake_available else None
        if ai_score is None and deepfake_score is None:
            raise MediaDeepfakeError(502, "sightengine_invalid_response")
        return {
            "score": ai_score, "deepfake_score": deepfake_score,
            "generator_scores": values.get("ai_generators", {}),
            "request_id": (payload.get("request") or {}).get("id"),
        }
    except MediaDeepfakeError:
        raise
    except Exception as exc:
        raise _provider_error(exc) from exc
