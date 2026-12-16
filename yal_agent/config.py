from dotenv import load_dotenv
import os

load_dotenv()

# OpenRouter configuration
MODEL = "openrouter/free"
RAG_EVIDENCE_MODEL = "google/gemma-4-26b-a4b-it:free"

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Existing company vLLM configuration (kept for later)
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL")
VLLM_API_KEY = os.getenv("VLLM_API_KEY")

TEMPERATURE = 0.2
MAX_TOKENS = 800
TIMEOUT_S = 60

CONFIDENCE_THRESHOLD = 0.6

PROMPT_VERSION = "v1"
