from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime, timezone
from app.db.session import Base


class UsageLog(Base):
    """
    One row per LLM API call.
    Captures everything needed for cost tracking and reporting.
    """
    __tablename__ = "usage_logs"

    id                = Column(Integer, primary_key=True, autoincrement=True)

    # Who made the call
    user              = Column(String(255), nullable=False, index=True)
    team              = Column(String(255), nullable=True,  index=True)

    # What was called
    model             = Column(String(255), nullable=False, index=True)
    provider          = Column(String(100), nullable=False, index=True)

    # Token counts (from provider response)
    prompt_tokens     = Column(Integer,  default=0, nullable=False)
    completion_tokens = Column(Integer,  default=0, nullable=False)
    total_tokens      = Column(Integer,  default=0, nullable=False)

    # Cost — calculated by LiteLLM's pricing tables
    cost_usd          = Column(Float,    default=0.0, nullable=False)

    # Performance
    latency_ms        = Column(Integer,  default=0,   nullable=False)

    # Status
    status            = Column(String(50), default="success", nullable=False)  # success | error
    error_message     = Column(Text,     nullable=True)

    # Audit
    created_at        = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:
        return (
            f"<UsageLog id={self.id} user={self.user!r} "
            f"model={self.model!r} cost=${self.cost_usd:.6f}>"
        )