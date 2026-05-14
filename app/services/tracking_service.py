from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.usage_log import UsageLog
from app.core.logging import get_logger

logger = get_logger(__name__)


async def log_usage(
    db: AsyncSession,
    *,
    user: str,
    team: str | None,
    model: str,
    provider: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    cost_usd: float,
    latency_ms: int,
    status: str = "success",
    error_message: str | None = None,
) -> UsageLog:
    """
    Write one usage record to the database.
    Called after every LLM response (success or failure).
    """
    record = UsageLog(
        user=user,
        team=team,
        model=model,
        provider=provider,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        status=status,
        error_message=error_message,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    logger.debug("Usage logged | id=%d user=%s cost=$%.6f", record.id, user, cost_usd)
    return record