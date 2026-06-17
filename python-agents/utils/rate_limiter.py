import time
import threading
import os
import sys

class RateLimiter:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if not cls._instance:
                cls._instance = super(RateLimiter, cls).__new__(cls, *args, **kwargs)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.lock = threading.Lock()
        
        # Read parameters from environment variables with sensible defaults
        self.max_requests = int(os.getenv("LLM_MAX_REQUESTS", "15"))
        self.window_seconds = float(os.getenv("LLM_WINDOW_SECONDS", "60.0"))
        self.min_delay = float(os.getenv("LLM_MIN_DELAY", "2.0"))
        self.rate_limit_cooldown = float(os.getenv("LLM_RATE_LIMIT_COOLDOWN", "15.0"))
        
        self.request_timestamps = []
        self.last_request_time = 0.0

    def wait_if_needed(self):
        with self.lock:
            now = time.time()
            
            # 1. Enforce minimum delay between requests
            time_since_last = now - self.last_request_time
            if time_since_last < self.min_delay:
                sleep_time = self.min_delay - time_since_last
                print(f"[RateLimiter] Enforcing minimum delay. Sleeping for {sleep_time:.2f}s...", file=sys.stderr)
                time.sleep(sleep_time)
                now = time.time()
            
            # 2. Enforce sliding window rate limit
            # Keep only timestamps within the window
            self.request_timestamps = [t for t in self.request_timestamps if now - t < self.window_seconds]
            
            if len(self.request_timestamps) >= self.max_requests:
                oldest_timestamp = self.request_timestamps[0]
                sleep_time = self.window_seconds - (now - oldest_timestamp)
                if sleep_time > 0:
                    print(f"[RateLimiter] Limit reached ({self.max_requests} reqs/{self.window_seconds}s). Sleeping for {sleep_time:.2f}s...", file=sys.stderr)
                    time.sleep(sleep_time)
                    now = time.time()
                
                # Cleanup window again
                self.request_timestamps = [t for t in self.request_timestamps if now - t < self.window_seconds]
            
            self.request_timestamps.append(now)
            self.last_request_time = now

    def handle_rate_limit_error(self, attempt: int):
        cooldown = self.rate_limit_cooldown * (2 ** attempt)
        print(f"[RateLimiter] HTTP 429 Too Many Requests detected. Cool down activation: sleeping for {cooldown:.2f}s (Attempt {attempt})...", file=sys.stderr)
        time.sleep(cooldown)
