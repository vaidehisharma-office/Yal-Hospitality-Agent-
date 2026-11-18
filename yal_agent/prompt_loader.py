from pathlib import Path


PROMPT_DIRECTORY = (
    Path(__file__).resolve().parent.parent / "prompts"
)


PROMPT_VERSIONS = {
    "v1": "hotel_agent_v1.txt",
    "v2": "hotel_agent_v2.txt",
}


def load_agent_prompt(version: str = "v2") -> str:
    """
    Load a specific version of the hotel agent prompt.
    """

    if version not in PROMPT_VERSIONS:
        raise ValueError(
            f"Unknown prompt version: {version}"
        )

    prompt_file = PROMPT_DIRECTORY / PROMPT_VERSIONS[version]

    if not prompt_file.is_file():
        raise FileNotFoundError(
            f"Prompt file not found: {prompt_file}"
        )

    return prompt_file.read_text(encoding="utf-8").strip()
