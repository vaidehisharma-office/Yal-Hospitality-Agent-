
import json

from yal_agent import config
from yal_agent.llm_client import client
from yal_agent.prompts import SYSTEM_PROMPT
from yal_agent.tool_definitions import TOOL_DEFINITIONS
from yal_agent.schemas import Intent
from yal_agent.tool_executor import execute_tool


def run_tool_loop(user_message: str, intent: Intent) -> str:
    """Ask the LLM to select tools, execute them, and return a final answer."""

    # Instructions for the hotel assistant
    system_message = """
You are an AI hotel hospitality assistant.

Your job is to help hotel guests with their requests.

IMPORTANT RULES:

1. When a guest requests a hotel service, select the appropriate tool.
2. Use the guest ID and room number provided in the message.
3. Never invent guest details or tool results.
4. Wait for the tool execution result before confirming a request.
5. If the tool succeeds, give the guest a friendly confirmation.
6. If the tool fails, politely explain that the request could not be completed.
7. Do not return intent-classification JSON.
8. Do not reveal internal reasoning or technical tool details.

For housekeeping requests, use create_housekeeping_ticket.
For maintenance requests, use create_maintenance_ticket.

You must use the available tools when a guest requests an action.
"""

    # Convert our tool definitions into OpenAI format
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

    # Start the conversation
    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]

    # Allow a maximum of three tool-calling rounds
    for round_number in range(3):

        response = client.chat.completions.create(
            model=config.MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=config.TEMPERATURE,
            max_tokens=400,
        )

        message = response.choices[0].message

        # If the model does not request a tool, return its answer
        if not message.tool_calls:
            return message.content or "I could not generate a response."

        # Add the assistant's tool request to the conversation
        messages.append(
            message.model_dump(exclude_none=True)
        )

        # Execute each requested tool
        for tool_call in message.tool_calls:

            tool_name = tool_call.function.name
            raw_arguments = tool_call.function.arguments or "{}"

            try:
                arguments = json.loads(raw_arguments)

                result = execute_tool(
                    intent=intent,
                    tool_name=tool_name,
                    arguments=arguments,
                )

            except (json.JSONDecodeError, TypeError):
                result = {
                    "success": False,
                    "error": "INVALID_ARGUMENTS",
                    "message": "The tool arguments were not valid JSON.",
                }

            # Send the tool result back to the model
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result),
            })

    return "I could not complete the request after several attempts."


if __name__ == "__main__":

    guest_message = (
    "I am guest GUEST101 in room 402. "
    "Smoke is coming from an electrical socket. "
    "Please send someone immediately."
    )

    final_answer = run_tool_loop(
        user_message=guest_message,
        intent=Intent.EMERGENCY,
    )

    print("\nGuest message:")
    print(guest_message)

    print("\nHotel assistant response:")
    print(final_answer)
