
import json
import time

from openai import OpenAI

from . import config
from .prompts import SYSTEM_PROMPT
from .tool_definitions import TOOL_DEFINITIONS


# Connect to OpenRouter
client = OpenAI(
    base_url=config.OPENROUTER_BASE_URL,
    api_key=config.OPENROUTER_API_KEY,
)


# Existing LLM function
def call_llm(text: str, model: str | None = None) -> dict:
    model_name = model or config.MODEL

    start_time = time.perf_counter()

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        temperature=config.TEMPERATURE,
        max_tokens=config.MAX_TOKENS,
    )

    latency_ms = int(
        (time.perf_counter() - start_time) * 1000
    )

    content = response.choices[0].message.content
    raw = json.loads(content)

    return {
        "raw": raw,
        "model": model_name,
        "latency_ms": latency_ms,
        "input_tokens": (
            response.usage.prompt_tokens if response.usage else 0
        ),
        "output_tokens": (
            response.usage.completion_tokens if response.usage else 0
        ),
        "cost": 0.0,
    }


# LLM function with tool-calling support
def call_llm_with_tools(
    text: str,
    model: str | None = None
) -> dict:

    model_name = model or config.MODEL

    tools = [
        {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["input_schema"],
            },
        }
        for tool in TOOL_DEFINITIONS
    ]

    start_time = time.perf_counter()

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        tools=tools,
        tool_choice="auto",
        temperature=config.TEMPERATURE,
        max_tokens=config.MAX_TOKENS,
    )

    latency_ms = int(
        (time.perf_counter() - start_time) * 1000
    )

    message = response.choices[0].message

    tool_calls = []

    if message.tool_calls:
        for tool_call in message.tool_calls:
            tool_calls.append({
                "id": tool_call.id,
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments,
            })

    return {
        "content": message.content,
        "tool_calls": tool_calls,
        "model": model_name,
        "latency_ms": latency_ms,
        "input_tokens": (
            response.usage.prompt_tokens if response.usage else 0
        ),
        "output_tokens": (
            response.usage.completion_tokens if response.usage else 0
        ),
    }
