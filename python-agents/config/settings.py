import os
from dotenv import load_dotenv

load_dotenv()

LARAVEL_API = os.getenv("LARAVEL_API_URL", "http://localhost:8000/api")

# API keys — referenced by the provider factory, never hardcoded in agents
PROVIDER_CREDENTIALS = {
    "ollama": {
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        "api_key": "ollama",   # Ollama ignores the key; value is a placeholder
    },
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "api_key": os.getenv("NVIDIA_API_KEY", ""),
    },
    "claude": {
        "base_url": "https://api.anthropic.com/v1",
        "api_key": os.getenv("ANTHROPIC_API_KEY", ""),
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "api_key": os.getenv("OPENAI_API_KEY", ""),
    },
}
