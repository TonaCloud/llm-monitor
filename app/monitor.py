"""Cost calculation and monitoring utilities."""

# Prices per million tokens (input, output)
MODEL_PRICING: dict[str, dict[str, float]] = {
    # Sonnet models
    "claude-sonnet-4-6":              {"input": 3.00,  "output": 15.00},
    "claude-sonnet-4-5":              {"input": 3.00,  "output": 15.00},
    "claude-sonnet-4-5-20250929":     {"input": 3.00,  "output": 15.00},
    "claude-sonnet-4-0":              {"input": 3.00,  "output": 15.00},
    # Haiku models
    "claude-haiku-4-5":               {"input": 0.25,  "output": 1.25},
    "claude-haiku-4-5-20251001":      {"input": 0.25,  "output": 1.25},
    "claude-3-haiku-20240307":        {"input": 0.25,  "output": 1.25},
    # Opus models (fallback)
    "claude-opus-4-6":                {"input": 15.00, "output": 75.00},
    "claude-opus-4-5":                {"input": 15.00, "output": 75.00},
}

DEFAULT_PRICING = {"input": 3.00, "output": 15.00}


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = MODEL_PRICING.get(model, DEFAULT_PRICING)
    cost = (input_tokens * pricing["input"] + output_tokens * pricing["output"]) / 1_000_000
    return round(cost, 8)
