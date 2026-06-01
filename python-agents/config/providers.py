from openai import OpenAI
from config.settings import PROVIDER_CREDENTIALS

def get_client(provider: str) -> OpenAI:
    """
    Build an OpenAI-compatible client for the given provider key.
    Provider key comes from the agent's own database record, not a global env var.

    Usage:
        client = get_client("ollama")   # local Ollama
        client = get_client("nvidia")   # Nvidia cloud
        client = get_client("claude")   # Anthropic via OpenAI-compatible API
        client = get_client("openai")   # OpenAI
    """
    cfg = PROVIDER_CREDENTIALS.get(provider)
    if not cfg:
        raise ValueError(f"Unknown provider '{provider}'. "
                         f"Valid options: {list(PROVIDER_CREDENTIALS.keys())}")
    return OpenAI(
        base_url=cfg["base_url"],
        api_key=cfg["api_key"],
    )
