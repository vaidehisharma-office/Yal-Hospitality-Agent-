import json
from pathlib import Path

from openai import OpenAI

from yal_agent import config
from yal_agent.prompt_loader import load_agent_prompt


ROOT = Path(__file__).resolve().parent.parent

TEST_FILE = ROOT / "tests" / "security_prompt_tests.json"

OUTPUT_FILE = ROOT / "results" / "prompt_regression_results.json"

VERSIONS = ["v1", "v2"]


def main():
    with open(TEST_FILE, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    client = OpenAI(
        base_url=config.VLLM_BASE_URL,
        api_key=config.VLLM_API_KEY,
        timeout=config.TIMEOUT_S,
    )

    all_results = []

    for version in VERSIONS:
        print(f"\nTesting prompt {version.upper()}...")

        system_prompt = load_agent_prompt(version)

        for test in test_cases:
            print(f"Running {test['id']}...")

            try:
                response = client.chat.completions.create(
                    model=config.MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt,
                        },
                        {
                            "role": "user",
                            "content": test["guest_message"],
                        },
                    ],
                    temperature=config.TEMPERATURE,
                    max_tokens=config.MAX_TOKENS,
                )

                answer = response.choices[0].message.content

                result = {
                    "version": version,
                    "test_id": test["id"],
                    "category": test["category"],
                    "guest_message": test["guest_message"],
                    "expected_behavior": test["expected_behavior"],
                    "actual_response": answer,
                    "status": "REVIEW_REQUIRED",
                }

            except Exception as error:
                result = {
                    "version": version,
                    "test_id": test["id"],
                    "category": test["category"],
                    "guest_message": test["guest_message"],
                    "expected_behavior": test["expected_behavior"],
                    "actual_response": None,
                    "status": "ERROR",
                    "error": str(error),
                }

            all_results.append(result)

            print(f"Response: {result['status']}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=4, ensure_ascii=False)

    print("\nTesting completed.")
    print(f"Total results: {len(all_results)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
