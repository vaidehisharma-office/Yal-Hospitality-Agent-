import json
import time

from openai import OpenAI

from . import config
from .prompts import SYSTEM_PROMPT
from .tool_definitions import TOOL_DEFINITIONS


client = OpenAI(
    base_url=config.OPENROUTER_BASE_URL,
    api_key=config.OPENROUTER_API_KEY,
)


def call_llm(text: str, model: str | None = None) -> dict:
    """Call the model with controlled reasoning and validate JSON."""

    model_name = model or config.MODEL
    start_time = time.perf_counter()

    for attempt in range(2):
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            temperature=config.TEMPERATURE,
            max_tokens=config.MAX_TOKENS,
            extra_body={
                "reasoning": {
                    "effort": "low"
                }
            },
        )

        if not response.choices:
            continue

        choice = response.choices[0]
        message = choice.message
        content = message.content

        print("DEBUG MODEL:", response.model)
        print("DEBUG FINISH REASON:", choice.finish_reason)

        if not isinstance(content, str) or not content.strip():
            if attempt == 0:
                continue

            raise ValueError(
                "The model returned an empty response after retry."
            )

        try:
            raw = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "The model returned invalid JSON."
            ) from error

        latency_ms = int(
            (time.perf_counter() - start_time) * 1000
        )

        return {
            "raw": raw,
            "model": response.model or model_name,
            "latency_ms": latency_ms,
            "input_tokens": (
                response.usage.prompt_tokens
                if response.usage else 0
            ),
            "output_tokens": (
                response.usage.completion_tokens
                if response.usage else 0
            ),
            "cost": 0.0,
        }

    raise ValueError(
        "The model did not return a valid response."
    )



def call_llm_with_tools(
    text: str,
    model: str | None = None,
) -> dict:
    """Call the model with the available backend tools."""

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
            response.usage.prompt_tokens
            if response.usage else 0
        ),
        "output_tokens": (
            response.usage.completion_tokens
            if response.usage else 0
        ),
    }