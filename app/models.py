from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    model: Optional[str] = "claude-haiku-4-5-20251001"
    max_tokens: Optional[int] = 1024
    system: Optional[str] = None


class ChatResponse(BaseModel):
    id: str
    model: str
    content: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float
    timestamp: datetime


class StatsResponse(BaseModel):
    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_latency_ms: float
    total_cost_usd: float
    total_input_tokens: int
    total_output_tokens: int
    error_rate: float
