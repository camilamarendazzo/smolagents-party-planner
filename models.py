import os
from typing import NamedTuple

from dotenv import load_dotenv
from smolagents import OpenAIServerModel

load_dotenv()


class Provider(NamedTuple):
    api_base: str
    api_key_env: str | None  # None when no key is needed
    default_model: str
    max_tokens: int


# OpenAI-compatible endpoints: switching provider only changes the URL, key and model
PROVIDERS = {
    # Free tier allows 1,000 output tokens/min and reserves max_tokens per request,
    # so a low cap fits more requests per minute.
    # gpt-oss models break smolagents' tool-call format on Groq, hence Qwen.
    "groq": Provider(
        "https://api.groq.com/openai/v1", "GROQ_API_KEY", "qwen/qwen3.8-27b", 500
    ),
    "ollama": Provider("http://localhost:11434/v1", None, "qwen2.5-coder:7b", 2096),
}


def build_model() -> OpenAIServerModel:
    """Create the model from MODEL_PROVIDER (default: groq) and optional MODEL_ID."""
    provider = PROVIDERS[os.getenv("MODEL_PROVIDER", "groq")]
    api_key = "not-needed"  # Ollama ignores it
    if provider.api_key_env:
        api_key = os.getenv(provider.api_key_env)
        if not api_key:
            raise RuntimeError(f"Set {provider.api_key_env} in your .env file.")
    return OpenAIServerModel(
        model_id=os.getenv("MODEL_ID", provider.default_model),
        api_base=provider.api_base,
        api_key=api_key,
        max_tokens=provider.max_tokens,
        temperature=0.1,
        # On rate limits, wait as long as the provider asks (a few retries) instead
        # of smolagents' long silent backoff
        client_kwargs={"timeout": 60, "max_retries": 3},
        retry=False,
    )
