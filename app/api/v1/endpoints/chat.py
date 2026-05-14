from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse, UsageSummary
from app.services.llm_service import call_llm
from app.services.tracking_service import log_usage
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Send a message to any LLM",
    description=(
        "Pass any LiteLLM-supported model name. "
        "The gateway routes the request to the correct provider, "
        "captures token usage and cost, and logs everything."
    ),
)
async def chat(
    req: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    messages = [m.model_dump() for m in req.messages]

    # ── Call the LLM ────────────────────────────────────────────────────────
    try:
        result = await call_llm(
            model=req.model,
            messages=messages,
            max_tokens=req.max_tokens,
            temperature=req.temperature,
        )
    except RuntimeError as e:
        # Log the failed call too — still useful for billing / debugging
        await log_usage(
            db,
            user=req.user,
            team=req.team,
            model=req.model,
            provider="unknown",
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            cost_usd=0.0,
            latency_ms=0,
            status="error",
            error_message=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )

    # ── Persist usage ────────────────────────────────────────────────────────
    await log_usage(
        db,
        user=req.user,
        team=req.team,
        model=req.model,
        provider=result["provider"],
        prompt_tokens=result["prompt_tokens"],
        completion_tokens=result["completion_tokens"],
        total_tokens=result["total_tokens"],
        cost_usd=result["cost_usd"],
        latency_ms=result["latency_ms"],
        status="success",
    )

    return ChatResponse(
        id=result["id"],
        model=req.model,
        provider=result["provider"],
        content=result["content"],
        usage=UsageSummary(
            prompt_tokens=result["prompt_tokens"],
            completion_tokens=result["completion_tokens"],
            total_tokens=result["total_tokens"],
        ),
        cost_usd=result["cost_usd"],
        latency_ms=result["latency_ms"],
    )