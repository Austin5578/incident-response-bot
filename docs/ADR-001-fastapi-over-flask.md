# ADR-001 — FastAPI over Flask

**Status:** accepted
**Date:** 2026-04-08
**Author:** Austin Isibor

## Context

Webhook services like this one are I/O-bound — each incoming alert triggers ~5 outbound HTTP calls (Grafana search, Grafana render, Jira create, Slack post, optionally a follow-up). The service does almost no CPU work; it's gluing APIs together.

I had to pick between Flask (familiar, single-threaded WSGI), Flask with async extensions, or FastAPI (async-native, Pydantic-based).

## Decision

**FastAPI.**

## Why

1. **Async makes the I/O cost cheap.** With Flask sync, each webhook holds a worker thread for ~1-2 seconds while waiting on Slack/Jira/Grafana sequentially. FastAPI with `httpx.AsyncClient` overlaps those calls — total latency drops to roughly the slowest single call (~300ms) instead of the sum.

2. **Pydantic v2 for free.** PagerDuty's webhook payload is deeply nested with optional fields. Hand-parsing with `request.json["event"]["data"]["service"]["summary"]` is fragile. Pydantic gives me typed payload validation + nice error messages on malformed input for ~10 lines of model code.

3. **OpenAPI / Swagger built in.** When someone else needs to add an endpoint, the FastAPI `/docs` route is a self-documenting reference. No separate Swagger config.

4. **Modern Python idiom matches my codebase.** Type hints, dataclasses, async — FastAPI doesn't fight these. Flask predates a lot of modern Python and feels like swimming upstream when you want types.

## Trade-offs we accept

- ⚠️ **More magic.** FastAPI's dependency injection (`Depends(...)`) and Pydantic model validation happen behind the scenes. New engineers need a brief orientation on what `Body(...)` and `Header(...)` actually do. Flask is "what you write is what runs."
- ⚠️ **Async creep.** Once you're in async-land, you can't easily call sync code without `asyncio.to_thread()`. Most of the Python ecosystem is still sync-by-default. The slack-sdk is fine because they ship an async client; less common libraries can be a pain.
- ⚠️ **Slightly heavier image.** FastAPI + uvicorn + pydantic v2 = ~80MB container vs Flask+gunicorn ~60MB. Not meaningful at this scale, but real.

## What changes if we revisit

- If the bot ever needs to do significant CPU work (parsing huge payloads, doing analytics) — async becomes less of a win and threadpools matter more. At that point either profile and tune, or move that work to a separate worker queue (Celery / RQ).
- If we want to share auth + middleware with a larger Python codebase that's already Flask — re-evaluating consistency vs the perf win.
