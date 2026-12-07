from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class NewsSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tema: str = Field(min_length=2, max_length=200)
    pais: Literal["ao", "br", "pt", "world"] = "ao"
    idioma: Literal["pt", "en", "es"] = "pt"
    limite: int = Field(default=15, ge=1, le=30)
    force_refresh: bool = False


class NewsHeadline(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titulo: str = Field(min_length=3, max_length=300)
    fonte: str = Field(min_length=1, max_length=160)
    data_publicacao: str | None = Field(default=None, max_length=40)


class NewsInsightRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tema: str = Field(min_length=2, max_length=200)
    idioma: Literal["pt", "en", "es"] = "pt"
    artigos: list[NewsHeadline] = Field(min_length=1, max_length=15)


class ImageInvestigationSourcesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=2, max_length=200)
    pais: Literal["ao", "br", "pt"] = "ao"
    limite: int = Field(default=3, ge=1, le=5)

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("query must contain at least two non-space characters")
        return normalized


class NewsToolInvocation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)


class InvestigationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=240)
    summary: str | None = Field(default=None, max_length=10_000)
    jurisdiction: str | None = Field(default=None, max_length=64)


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["text", "link", "image", "video", "document", "audio"]
    value: str = Field(min_length=1, max_length=100_000)
    source_url: str | None = Field(default=None, max_length=2_000)
    source_name: str | None = Field(default=None, max_length=240)


class ReviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verdict: Literal["verified_true", "verified_false", "misleading", "synthetic", "unknown"]
    rationale: str = Field(min_length=10, max_length=10_000)
    reviewer: str = Field(min_length=2, max_length=160)
    verified: bool = False


class ModelApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approved_by: str = Field(min_length=2, max_length=160)
