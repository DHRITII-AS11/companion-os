"""Validated request contracts."""
from pydantic import BaseModel, Field
from typing import Any, Literal
class ResourceCreate(BaseModel):
    title: str = Field(min_length=1,max_length=240)
    status: str = "active"
    payload: dict[str,Any] = Field(default_factory=dict)
class ResourceUpdate(BaseModel):
    title: str|None = Field(default=None,max_length=240)
    status: str|None = None
    payload: dict[str,Any]|None = None
class ChatRequest(BaseModel):
    message: str = Field(min_length=1,max_length=12000)
    conversation_id: int|None = None
class MemoryCreate(BaseModel):
    category: str = Field(default="general", min_length=1, max_length=48, pattern=r"^[a-zA-Z0-9_-]+$")
    content: str = Field(min_length=1,max_length=10000)
    importance: int = Field(default=3,ge=1,le=5)
    tags: list[str] = Field(default_factory=list, max_length=30)
    source_ref: str | None = Field(default=None, max_length=240)

class MemoryUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=48, pattern=r"^[a-zA-Z0-9_-]+$")
    content: str | None = Field(default=None, min_length=1, max_length=10000)
    importance: int | None = Field(default=None, ge=1, le=5)
    tags: list[str] | None = Field(default=None, max_length=30)
    source_ref: str | None = Field(default=None, max_length=240)
class MissionRequest(BaseModel):
    title: str = Field(min_length=1,max_length=240)
    objective: str = Field(min_length=1,max_length=5000)
    mode: Literal["guided", "challenge", "autonomous"] = "guided"


class AcademyStageEvidence(BaseModel):
    evidence: str = Field(min_length=12, max_length=12000)

class AcademyAssessmentRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=80)

class AcademyProjectSubmission(BaseModel):
    repository_url: str | None = Field(default=None, max_length=2048)
    summary: str = Field(min_length=30, max_length=12000)
    files: list[str] = Field(default_factory=list, max_length=100)

class AcademyProjectReview(BaseModel):
    scores: dict[str, int]
    notes: str = Field(default="", max_length=12000)

class SandboxFile(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    content: str = Field(max_length=64000)

class SandboxRunRequest(BaseModel):
    files: list[SandboxFile] = Field(min_length=1, max_length=12)
    entrypoint: str = Field(default="main.py", max_length=128)
    stdin: str = Field(default="", max_length=12000)
    timeout_seconds: int = Field(default=5, ge=1, le=8)

class TutorFeedbackRequest(BaseModel):
    skill_id: int
    stage: str = Field(min_length=1, max_length=32)
    response: str = Field(min_length=1, max_length=12000)

class GitHubPublishRequest(BaseModel):
    owner: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9-]+$")
    repository: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    path: str = Field(default="COMPANION_LEARNING_JOURNEY.md", min_length=1, max_length=240)
    confirm_publish: bool = False

class RazorpayOrderRequest(BaseModel):
    amount_inr: int = Field(ge=1, le=100000)
    description: str = Field(min_length=1, max_length=240)

class RazorpayVerifyRequest(BaseModel):
    order_id: str = Field(min_length=5, max_length=128)
    payment_id: str = Field(min_length=5, max_length=128)
    signature: str = Field(min_length=32, max_length=256)


class RazorpaySubscriptionRequest(BaseModel):
    plan_id: str = Field(min_length=8, max_length=64, pattern=r"^plan_[A-Za-z0-9]+$")
    total_count: int = Field(default=12, ge=1, le=120)
    quantity: int = Field(default=1, ge=1, le=100)
    customer_notify: bool = True


class RazorpaySubscriptionCancelRequest(BaseModel):
    confirm_cancel: bool = False
    cancel_at_cycle_end: bool = False


class RazorpayRefundRequest(BaseModel):
    confirm_refund: bool = False
    idempotency_key: str = Field(min_length=16, max_length=160, pattern=r"^[A-Za-z0-9._:-]+$")
    amount_inr: int | None = Field(default=None, ge=1, le=100000)


class ChallengeAssessmentRequest(BaseModel):
    files: list[SandboxFile] = Field(min_length=1, max_length=12)
    entrypoint: str = Field(default="main.py", max_length=128)
