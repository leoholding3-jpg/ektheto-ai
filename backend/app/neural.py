"""A small, auditable neural classifier for reviewed text and URLs.

It learns only from evidence that a reviewer explicitly marked as verified.
Image and video deepfake assessment remains a separate model/provider problem.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import SessionLocal
from .models import Evidence, ModelVersion, Review

FEATURES = 512
HIDDEN = 32
MINIMUM_TRAINING_EXAMPLES = 30
NEGATIVE_VERDICTS = {"verified_false", "misleading", "synthetic"}


def _features(value: str) -> np.ndarray:
    vector = np.zeros(FEATURES, dtype=np.float32)
    for token in value.lower().split():
        index = int.from_bytes(hashlib.sha256(token.encode("utf-8")).digest()[:4], "big") % FEATURES
        vector[index] += 1.0
    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector


def _training_set(db: Session) -> tuple[np.ndarray, np.ndarray]:
    rows = db.execute(
        select(Evidence.value, Evidence.source_url, Review.verdict)
        .join(Review, Review.evidence_id == Evidence.id)
        .where(Evidence.kind.in_(["text", "link", "audio"]))
        .where(Review.verified.is_(True))
    ).all()
    samples = [row for row in rows if row.verdict in NEGATIVE_VERDICTS | {"verified_true"}]
    if len(samples) < MINIMUM_TRAINING_EXAMPLES:
        raise ValueError("insufficient_verified_examples")
    labels = np.array([0 if row.verdict == "verified_true" else 1 for row in samples], dtype=np.int64)
    if len(set(labels.tolist())) < 2:
        raise ValueError("both_classes_required")
    matrix = np.stack([_features(f"{row.value} {row.source_url or ''}") for row in samples])
    return matrix, labels


def train_candidate_model(db: Session, approved_by: str | None = None) -> ModelVersion:
    """Train an intentionally small two-class MLP and register it as a candidate.

    It never activates a model by itself. A reviewer must approve a candidate
    after evaluating it on a held-out, independently labelled set.
    """
    x, y = _training_set(db)
    rng = np.random.default_rng(2026)
    w1 = rng.normal(0, 0.05, (FEATURES, HIDDEN)).astype(np.float32)
    b1 = np.zeros(HIDDEN, dtype=np.float32)
    w2 = rng.normal(0, 0.05, (HIDDEN, 2)).astype(np.float32)
    b2 = np.zeros(2, dtype=np.float32)
    targets = np.eye(2, dtype=np.float32)[y]
    for _ in range(120):
        hidden = np.maximum(0, x @ w1 + b1)
        logits = hidden @ w2 + b2
        probabilities = np.exp(logits - logits.max(axis=1, keepdims=True))
        probabilities /= probabilities.sum(axis=1, keepdims=True)
        grad_logits = (probabilities - targets) / len(x)
        grad_w2 = hidden.T @ grad_logits
        grad_b2 = grad_logits.sum(axis=0)
        grad_hidden = grad_logits @ w2.T
        grad_hidden[hidden <= 0] = 0
        w1 -= 0.12 * (x.T @ grad_hidden)
        b1 -= 0.12 * grad_hidden.sum(axis=0)
        w2 -= 0.12 * grad_w2
        b2 -= 0.12 * grad_b2
    predicted = np.argmax((np.maximum(0, x @ w1 + b1) @ w2 + b2), axis=1)
    accuracy = float((predicted == y).mean())
    settings = get_settings()
    artifact_dir = Path(settings.model_artifacts_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    version = f"text-risk-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    artifact = artifact_dir / f"{version}.npz"
    np.savez_compressed(artifact, w1=w1, b1=b1, w2=w2, b2=b2)
    model = ModelVersion(
        name="ektheto-reviewed-text-risk-mlp",
        version=version,
        artifact_path=str(artifact),
        metrics_json=json.dumps({"training_accuracy": round(accuracy, 4), "metric_scope": "training_only", "modalities": ["text", "link", "audio_transcript"]}),
        training_examples=len(y),
        approved_by=approved_by,
        status="candidate",
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


def maybe_train_candidate() -> None:
    """Create one candidate after each ten new verified labels, never activate it."""
    db = SessionLocal()
    try:
        verified_count = db.scalar(select(func.count()).select_from(Review).where(Review.verified.is_(True))) or 0
        latest_examples = db.scalar(select(func.max(ModelVersion.training_examples))) or 0
        if verified_count >= MINIMUM_TRAINING_EXAMPLES and verified_count >= latest_examples + 10:
            train_candidate_model(db)
    finally:
        db.close()
