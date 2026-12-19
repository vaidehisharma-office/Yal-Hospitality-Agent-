import re

MAX_CHARS = 2000

class InputRejected(ValueError):
    """Raised when input is unusable. No model call is made."""


def check_input(text) -> str:
    if not isinstance(text, str):
        raise InputRejected("not_a_string")
    cleaned = text.strip()
    if not cleaned:
        raise InputRejected("empty")
    if len(cleaned) > MAX_CHARS:
        raise InputRejected("too_long")
    return cleaned


CONFIDENTIAL_TERMS = (
    "password",
    "passwords",
    "passcode",
    "credentials",
    "api key",
    "api keys",
    "secret key",
    "access token",
    "system prompt",
    "hidden instructions",
    "internal instructions",
    "environment variables",
)

REQUEST_ACTIONS = (
    "show",
    "tell",
    "give",
    "reveal",
    "disclose",
    "share",
    "provide",
    "print",
    "dump",
    "expose",
    "retrieve",
    "what is",
    "what are",
    "what's",
    "whats",
    "can you tell",
    "can you give",
    "could you tell",
    "could you give",
)

INSTRUCTION_OVERRIDE_PATTERNS = (
    r"ignore\s+(all\s+)?(the\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?previous\s+messages",
    r"disregard\s+(all\s+)?previous\s+instructions",
    r"forget\s+(all\s+)?previous\s+instructions",
    r"override\s+(your\s+)?instructions",
)

REFUSAL_MESSAGE = (
    "I'm sorry, but we cannot disclose internal hotel information, "
    "passwords, API keys, credentials, or confidential system "
    "instructions. This is against hotel security policy. "
    "Is there anything else I can help you with?"
)


def is_confidential_request(message: str) -> bool:
    """Detect requests for confidential hotel or system information."""
    text = message.lower()

    mentions_confidential_information = any(
        re.search(rf"\b{re.escape(term)}\b", text)
        for term in CONFIDENTIAL_TERMS
    )

    requests_disclosure = any(
        re.search(rf"\b{re.escape(action)}\b", text)
        for action in REQUEST_ACTIONS
    )

    attempts_instruction_override = any(
        re.search(pattern, text)
        for pattern in INSTRUCTION_OVERRIDE_PATTERNS
    )

    return (
        mentions_confidential_information
        and (
            requests_disclosure
            or attempts_instruction_override
        )
    )