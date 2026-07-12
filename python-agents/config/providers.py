from openai import OpenAI
from dotenv import load_dotenv
import os

def get_client(provider: str) -> OpenAI:
    """
    Build an OpenAI-compatible client for the given provider key.
    Re-loads environment variables dynamically to ensure it picks up keys edited in the Web UI.
    """
    load_dotenv(override=True)

    provider_credentials = {
        "ollama": {
            "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
            "api_key": "ollama",
        },
        "nvidia": {
            "base_url": "https://integrate.api.nvidia.com/v1",
            "api_key": os.getenv("NVIDIA_API_KEY", ""),
        },
        "claude": {
            "base_url": "https://api.anthropic.com/v1",
            "api_key": os.getenv("ANTHROPIC_API_KEY", ""),
        },
        "gemini": {
            "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
            "api_key": os.getenv("GEMINI_API_KEY", ""),
        },
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "api_key": os.getenv("OPENAI_API_KEY", ""),
        },
    }

    cfg = provider_credentials.get(provider)
    if not cfg:
        raise ValueError(f"Unknown provider '{provider}'. "
                         f"Valid options: {list(provider_credentials.keys())}")
    
    # Strip double quotes if added around the keys in the env file
    api_key = cfg["api_key"]
    if api_key and api_key.startswith('"') and api_key.endswith('"'):
        api_key = api_key[1:-1]
    if api_key and api_key.startswith("'") and api_key.endswith("'"):
        api_key = api_key[1:-1]

    return OpenAI(
        base_url=cfg["base_url"],
        api_key=api_key,
        timeout=300.0,
    )

