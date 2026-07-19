from abc import ABC, abstractmethod
from config.providers import get_client
from config.settings import LARAVEL_API
from utils.logger import setup_logging
import httpx

setup_logging()

class BaseAgent(ABC):
    def __init__(self, agent_id: str, agent_type: str):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.identity = self._load_identity()

        # Provider and model are per-agent — read from the DB record
        self.provider = self.identity["provider"]   # e.g. "ollama", "nvidia", "claude"
        self.model    = self.identity["model"]       # e.g. "llama3", "claude-sonnet-4-6"
        self.client   = get_client(self.provider)

    def _load_identity(self) -> dict:
        """Fetch the agent record (including provider, model, soul, identity, personality)."""
        r = httpx.get(f"{LARAVEL_API}/{self.agent_type}s/{self.agent_id}")
        r.raise_for_status()
        return r.json()

    def think(self, system_prompt: str, user_message: str) -> str:
        """
        Send a prompt to this agent's configured provider and model.
        All four providers share the same OpenAI-compatible interface.
        """
        import time
        from utils.rate_limiter import RateLimiter
        
        max_retries = 3
        for attempt in range(max_retries + 1):
            try:
                # Apply rate limiting
                RateLimiter().wait_if_needed()
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user",   "content": user_message},
                    ],
                    timeout=300.0,
                    max_tokens=4096,
                )
                return response.choices[0].message.content or ""
            except Exception as e:
                # Detect rate limits (429, Too Many Requests)
                is_rate_limit = False
                if "429" in str(e) or "rate limit" in str(e).lower() or "too many requests" in str(e).lower():
                    is_rate_limit = True
                if type(e).__name__ == "RateLimitError":
                    is_rate_limit = True
                
                if attempt == max_retries:
                    raise RuntimeError(f"Failed to generate text using model '{self.model}' via provider '{self.provider}'. Details: {str(e)}")
                
                if is_rate_limit:
                    task_id = getattr(self, "current_task_id", "system")
                    self.log(task_id, f"Rate limit detected. Cool down active. Retrying...")
                    RateLimiter().handle_rate_limit_error(attempt)
                else:
                    time.sleep(2 ** attempt)

    def log(self, task_id: str, message: str):
        httpx.post(f"{LARAVEL_API}/tasks/{task_id}/logs", json={
            "agent_type": self.agent_type,
            "agent_id":   self.agent_id,
            "message":    message,
        })

    def update_identity(self, soul: str, identity: str, personality: str):
        httpx.put(f"{LARAVEL_API}/{self.agent_type}s/{self.agent_id}", json={
            "soul":        soul,
            "identity":    identity,
            "personality": personality,
        })

    @abstractmethod
    def handle(self, payload: dict) -> dict:
        pass
