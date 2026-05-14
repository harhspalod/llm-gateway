from pydantic import BaseModel
from typing import Optional


class OverviewStats(BaseModel):
    total_calls: int
    total_tokens: int
    total_cost_usd: float
    avg_latency_ms: float
    success_calls: int
    error_calls: int


class ModelStats(BaseModel):
    model: str
    provider: str
    calls: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    avg_latency_ms: float


class UserStats(BaseModel):
    user: str
    team: Optional[str]
    calls: int
    total_tokens: int
    cost_usd: float


class TeamStats(BaseModel):
    team: str
    calls: int
    total_tokens: int
    cost_usd: float


class DailyStats(BaseModel):
    day: str
    calls: int
    total_tokens: int
    cost_usd: float


class LogEntry(BaseModel):
    id: int
    user: str
    team: Optional[str]
    model: str
    provider: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    latency_ms: int
    status: str
    created_at: str