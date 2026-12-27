from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    speaker: str = Field(max_length=80)
    utterance: str = Field(min_length=1, max_length=2000)
    timestamp: str = Field(default="", max_length=40)


class AnalysisRequest(BaseModel):
    """A transcript that a person has already checked."""
    model_config = ConfigDict(extra="forbid")
    turns: list[Turn] = Field(min_length=1, max_length=1000)
    score_speakers: Optional[list[str]] = Field(
        default=None, max_length=10, description='For example ["VTS"]. Leave out to assess every turn.')


class Finding(BaseModel):
    aspect_id: str
    aspect: str
    theme: str
    risk: Literal["Critical", "High", "Advisory"]
    turn: int
    speaker: str
    time: str
    utterance: str
    expected: str
    method: str
    fixed_confidence: float = Field(
        description="A constant written into the rule by hand. It is NOT a measured probability.")


class Alert(BaseModel):
    aspect_id: str
    aspect: str
    turn: int
    speaker: str
    time: str
    utterance: str
    expected: str


class Checks(BaseModel):
    run: int
    passed: int
    failed: int
    errored: int
    not_evaluable: int


class Provenance(BaseModel):
    """What produced a result; store it with the result."""
    engine_version: str
    engine_sha256: str = Field(description="Hash of the engine's Python source files")
    critical_policy: str
    critical_aspects: list[str]
    policy_sha256: str
    over_expected: str


class AnalysisResult(BaseModel):
    status: Literal["scored", "escalated"]
    score: Optional[float] = Field(description="Null when escalated: scoring stops on a critical finding.")
    alerts: list[Alert]
    findings: list[Finding]
    checks: Checks
    not_evaluable: dict[str, str]
    errors: list[dict]
    provenance: Provenance


class Aspect(BaseModel):
    id: str
    name: str
    method: str
    state: Literal["scored", "on_trial", "not_evaluable", "unscored"]
    critical: Literal["always", "in_distress", "no"]


class EngineInfo(BaseModel):
    provenance: Provenance
    aspects: list[Aspect]


# ── web app ─────────────────────────────────────────────────────────────────
class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class Me(BaseModel):
    email: str
    role: Literal["instructor", "trainee"]
    person_code: Optional[str]


class NewUser(BaseModel):
    email: str = Field(max_length=254, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")
    role: Literal["instructor", "trainee"]


class UserOut(BaseModel):
    id: str
    email: str
    role: str
    person_code: Optional[str]
    state: Literal["invited", "active", "disabled"]


class Invited(BaseModel):
    user: UserOut
    token: str


class Access(BaseModel):
    disabled: bool


class Link(BaseModel):
    token: str = Field(max_length=100)


class Accept(Link):
    password: str = Field(max_length=200)
    read_notice: bool
    adult: bool


class NewPassword(BaseModel):
    current: str = Field(max_length=200)
    new: str = Field(max_length=200)


class Notice(BaseModel):
    """The facts behind the privacy notice."""
    engines: list[str]
    keep_unchecked_days: int
    contact: str


class Invitation(BaseModel):
    email: str
    role: str
    first_time: bool


class TranscriptText(BaseModel):
    text: str = Field(min_length=1, max_length=500_000)
    kind: Literal["text", "csv"] = "text"


class NewAssessment(AnalysisRequest):
    title: str = Field(min_length=1, max_length=120)
    person_code: Optional[str] = Field(default=None, max_length=12)
    recording_id: Optional[str] = Field(default=None, max_length=24)
    confirmed: bool = Field(default=False, description="A person has checked the transcript against the recording")
    keep_audio: bool = False
