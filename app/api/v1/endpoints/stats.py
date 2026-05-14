from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text

from app.db.session import get_db
from app.db.models.usage_log import UsageLog
from app.schemas.stats import (
    OverviewStats, ModelStats, UserStats,
    TeamStats, DailyStats, LogEntry,
)

router = APIRouter()


@router.get(
    "/overview",
    response_model=OverviewStats,
    summary="Total cost, tokens, and calls",
)
async def overview(db: AsyncSession = Depends(get_db)) -> OverviewStats:
    result = await db.execute(
        select(
            func.count(UsageLog.id).label("total_calls"),
            func.sum(UsageLog.total_tokens).label("total_tokens"),
            func.sum(UsageLog.cost_usd).label("total_cost_usd"),
            func.avg(UsageLog.latency_ms).label("avg_latency_ms"),
            func.sum(
                func.cast(UsageLog.status == "success", func.Integer())
                if False else 1
            ).label("success_calls"),
        )
    )
    # Count by status separately for clarity
    status_result = await db.execute(
        select(UsageLog.status, func.count(UsageLog.id))
        .group_by(UsageLog.status)
    )
    status_counts = {row[0]: row[1] for row in status_result.all()}

    row = result.one()
    return OverviewStats(
        total_calls=row.total_calls or 0,
        total_tokens=row.total_tokens or 0,
        total_cost_usd=round(row.total_cost_usd or 0, 6),
        avg_latency_ms=round(row.avg_latency_ms or 0, 1),
        success_calls=status_counts.get("success", 0),
        error_calls=status_counts.get("error", 0),
    )


@router.get(
    "/by-model",
    response_model=list[ModelStats],
    summary="Cost and usage per model — sorted by spend",
)
async def by_model(db: AsyncSession = Depends(get_db)) -> list[ModelStats]:
    result = await db.execute(
        select(
            UsageLog.model,
            UsageLog.provider,
            func.count(UsageLog.id).label("calls"),
            func.sum(UsageLog.prompt_tokens).label("prompt_tokens"),
            func.sum(UsageLog.completion_tokens).label("completion_tokens"),
            func.sum(UsageLog.total_tokens).label("total_tokens"),
            func.sum(UsageLog.cost_usd).label("cost_usd"),
            func.avg(UsageLog.latency_ms).label("avg_latency_ms"),
        )
        .group_by(UsageLog.model, UsageLog.provider)
        .order_by(func.sum(UsageLog.cost_usd).desc())
    )
    return [
        ModelStats(
            model=r.model,
            provider=r.provider,
            calls=r.calls,
            prompt_tokens=r.prompt_tokens or 0,
            completion_tokens=r.completion_tokens or 0,
            total_tokens=r.total_tokens or 0,
            cost_usd=round(r.cost_usd or 0, 6),
            avg_latency_ms=round(r.avg_latency_ms or 0, 1),
        )
        for r in result.all()
    ]


@router.get(
    "/by-user",
    response_model=list[UserStats],
    summary="Cost and usage per user — sorted by spend",
)
async def by_user(db: AsyncSession = Depends(get_db)) -> list[UserStats]:
    result = await db.execute(
        select(
            UsageLog.user,
            UsageLog.team,
            func.count(UsageLog.id).label("calls"),
            func.sum(UsageLog.total_tokens).label("total_tokens"),
            func.sum(UsageLog.cost_usd).label("cost_usd"),
        )
        .group_by(UsageLog.user, UsageLog.team)
        .order_by(func.sum(UsageLog.cost_usd).desc())
    )
    return [
        UserStats(
            user=r.user,
            team=r.team,
            calls=r.calls,
            total_tokens=r.total_tokens or 0,
            cost_usd=round(r.cost_usd or 0, 6),
        )
        for r in result.all()
    ]


@router.get(
    "/by-team",
    response_model=list[TeamStats],
    summary="Cost and usage per team",
)
async def by_team(db: AsyncSession = Depends(get_db)) -> list[TeamStats]:
    result = await db.execute(
        select(
            UsageLog.team,
            func.count(UsageLog.id).label("calls"),
            func.sum(UsageLog.total_tokens).label("total_tokens"),
            func.sum(UsageLog.cost_usd).label("cost_usd"),
        )
        .where(UsageLog.team.isnot(None))
        .group_by(UsageLog.team)
        .order_by(func.sum(UsageLog.cost_usd).desc())
    )
    return [
        TeamStats(
            team=r.team,
            calls=r.calls,
            total_tokens=r.total_tokens or 0,
            cost_usd=round(r.cost_usd or 0, 6),
        )
        for r in result.all()
    ]


@router.get(
    "/by-day",
    response_model=list[DailyStats],
    summary="Daily cost and call volume — last 30 days",
)
async def by_day(db: AsyncSession = Depends(get_db)) -> list[DailyStats]:
    result = await db.execute(
        text("""
            SELECT
                date(created_at)   AS day,
                count(*)           AS calls,
                sum(total_tokens)  AS total_tokens,
                sum(cost_usd)      AS cost_usd
            FROM usage_logs
            GROUP BY date(created_at)
            ORDER BY day DESC
            LIMIT 30
        """)
    )
    return [
        DailyStats(
            day=r.day,
            calls=r.calls,
            total_tokens=r.total_tokens or 0,
            cost_usd=round(r.cost_usd or 0, 6),
        )
        for r in result.all()
    ]


@router.get(
    "/logs",
    response_model=list[LogEntry],
    summary="Raw request logs — most recent first",
)
async def logs(
    limit: int = Query(default=50, ge=1, le=500),
    user: str | None = Query(default=None, description="Filter by user"),
    model: str | None = Query(default=None, description="Filter by model"),
    db: AsyncSession = Depends(get_db),
) -> list[LogEntry]:
    query = select(UsageLog).order_by(UsageLog.created_at.desc()).limit(limit)

    if user:
        query = query.where(UsageLog.user == user)
    if model:
        query = query.where(UsageLog.model == model)

    result = await db.execute(query)
    return [
        LogEntry(
            id=log.id,
            user=log.user,
            team=log.team,
            model=log.model,
            provider=log.provider,
            prompt_tokens=log.prompt_tokens,
            completion_tokens=log.completion_tokens,
            total_tokens=log.total_tokens,
            cost_usd=log.cost_usd,
            latency_ms=log.latency_ms,
            status=log.status,
            created_at=log.created_at.isoformat(),
        )
        for log in result.scalars().all()
    ]