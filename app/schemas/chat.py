from pydantic import BaseModel, Field
from typing import Optional


class Message(BaseModel):
    role: str = Field(..., examples=["user", "assistant", "system"])
    content: str


class ChatRequest(BaseModel):
    model: str = Field(
        ...,
        examples=["claude-sonnet-4-5", "gpt-4o", "openrouter/mistralai/mistral-7b-instruct"],
        description="Any LiteLLM-supported model string.",
    )
    messages: list[Message]
    user: str = Field(
        default="anonymous",
        description="Username or user ID — used for per-user cost tracking.",
    )
    team: Optional[str] = Field(
        default=None,
        description="Team / department — used for team-level cost tracking.",
    )
    max_tokens: Optional[int] = Field(default=1000, ge=1, le=32000)
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0)


class UsageSummary(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatResponse(BaseModel):
    id: str
    model: str
    provider: str
    content: str
    usage: UsageSummary
    cost_usd: float
    latency_ms: int