import os
import time
import uuid
from datetime import datetime, timezone

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db, insert_request, get_stats, get_recent_requests
from app.models import ChatRequest, ChatResponse, StatsResponse
from app.monitor import calculate_cost

app = FastAPI(title="LLM Monitor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    request_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    model = req.model or "claude-haiku-4-5-20251001"

    messages = [{"role": m.role, "content": m.content} for m in req.messages]

    kwargs: dict = dict(
        model=model,
        max_tokens=req.max_tokens or 1024,
        messages=messages,
    )
    if req.system:
        kwargs["system"] = req.system

    start = time.perf_counter()
    try:
        response = client.messages.create(**kwargs)
        latency_ms = (time.perf_counter() - start) * 1000

        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = calculate_cost(model, input_tokens, output_tokens)

        text = next(
            (b.text for b in response.content if b.type == "text"), ""
        )

        insert_request(
            request_id=request_id,
            timestamp=timestamp,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=round(latency_ms, 2),
            cost_usd=cost,
            success=True,
        )

        return ChatResponse(
            id=request_id,
            model=model,
            content=text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=round(latency_ms, 2),
            cost_usd=cost,
            timestamp=datetime.fromisoformat(timestamp),
        )

    except anthropic.APIError as exc:
        latency_ms = (time.perf_counter() - start) * 1000
        insert_request(
            request_id=request_id,
            timestamp=timestamp,
            model=model,
            input_tokens=0,
            output_tokens=0,
            latency_ms=round(latency_ms, 2),
            cost_usd=0.0,
            success=False,
            error_msg=str(exc),
        )
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/stats", response_model=StatsResponse)
def stats():
    return StatsResponse(**get_stats())


@app.get("/requests")
def recent_requests(limit: int = 50):
    return get_recent_requests(limit)
