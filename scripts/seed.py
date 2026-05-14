"""
Seed the database with realistic sample data for development / demos.
Run from project root:  python scripts/seed.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.db.session import init_db, AsyncSessionLocal
from app.db.models.usage_log import UsageLog

SAMPLE_LOGS = [
    dict(user="alice",   team="engineering",  model="claude-sonnet-4-5",                     provider="anthropic",   prompt_tokens=320,  completion_tokens=180, total_tokens=500,  cost_usd=0.002145, latency_ms=1230),
    dict(user="bob",     team="product",      model="gpt-4o",                                provider="openai",      prompt_tokens=800,  completion_tokens=400, total_tokens=1200, cost_usd=0.006000, latency_ms=2100),
    dict(user="alice",   team="engineering",  model="gpt-4o-mini",                           provider="openai",      prompt_tokens=200,  completion_tokens=100, total_tokens=300,  cost_usd=0.000045, latency_ms=540),
    dict(user="carol",   team="data",         model="claude-sonnet-4-5",                     provider="anthropic",   prompt_tokens=150,  completion_tokens=90,  total_tokens=240,  cost_usd=0.001030, latency_ms=890),
    dict(user="bob",     team="product",      model="openrouter/mistralai/mistral-7b-instruct", provider="openrouter", prompt_tokens=400, completion_tokens=200, total_tokens=600,  cost_usd=0.000060, latency_ms=700),
    dict(user="dave",    team="engineering",  model="gpt-4o",                                provider="openai",      prompt_tokens=600,  completion_tokens=300, total_tokens=900,  cost_usd=0.004500, latency_ms=1800),
    dict(user="alice",   team="engineering",  model="claude-sonnet-4-5",                     provider="anthropic",   prompt_tokens=500,  completion_tokens=250, total_tokens=750,  cost_usd=0.003200, latency_ms=1100),
    dict(user="carol",   team="data",         model="gpt-4o-mini",                           provider="openai",      prompt_tokens=100,  completion_tokens=80,  total_tokens=180,  cost_usd=0.000027, latency_ms=430),
]


async def seed():
    await init_db()
    async with AsyncSessionLocal() as db:
        for data in SAMPLE_LOGS:
            db.add(UsageLog(**data))
        await db.commit()
    print(f"Seeded {len(SAMPLE_LOGS)} usage log entries.")


if __name__ == "__main__":
    asyncio.run(seed())