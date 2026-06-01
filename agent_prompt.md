# Antigravity Agentic System — Build Prompt

## Project Overview

You are building **Antigravity**, a hierarchical multi-agent task management system. The system uses a three-tier agent architecture (Parent Agent → Topic Agents → Sub-Agents) to decompose, delegate, execute, test, and report on tasks autonomously, with a human-in-the-loop at key decision points.

The stack is:
- **Laravel (PHP)** — backend API, database management, frontend web dashboard
- **Python** — agent runtime, inter-agent communication, LLM provider abstraction

---

## System Architecture

### Three-Tier Agent Hierarchy

```
User
 └── Parent Management Agent
       └── Topic Agent (one per topic/project)
             └── Sub-Agents (specialist workers, multiple per topic)
```

### Agent Roles

**Parent Management Agent**
- Accepts and analyses user prompts, routes them to the correct topic
- Loads quick summaries (≤ 5,000 chars) of each topic for context
- Answers high-level questions about any topic and its agents
- Assigns tasks to topic agents
- Notifies the user when tasks are completed or escalated

**Topic Management Agent** (one per topic)
- Breaks tasks into SMART goals
- Assigns sub-tasks to the most appropriate sub-agent based on skills, personality, and tools
- Updates the topic detailed summary only at pivot points (major completions, failures, scope changes). Summary cap: 5,000 characters
- Creates and runs test cases against completed sub-agent work
- On test failure: diagnoses the issue and redirects the responsible sub-agent with specific instructions
- On 3 consecutive failures for a single task: escalates to the user with full failure context
- Relays completion notifications to the parent agent

**Sub-Agents** (multiple per topic)
- Execute assigned tasks
- Determine which tools are required
- Update their own `soul`, `identity`, and `personality` records in the database after each task
- Return a structured summary: what was achieved and how

---

## Database Schema

All agent state, identity, and memory is persisted in the database. No flat files.

### Tables

```
topics
  id, title, description, directory_path, status, created_at, updated_at

topic_agents
  id, topic_id, model, provider, soul, identity, personality,
  detailed_summary (TEXT, ≤5000 chars), created_at, updated_at

parent_agent
  id, model, provider, soul, identity, personality, created_at, updated_at

parent_topic_summaries
  id, parent_agent_id, topic_id, quick_summary (TEXT), last_synced_at

sub_agents
  id, topic_agent_id, name, model, provider, soul, identity, personality,
  skills (JSON), tools (JSON), created_at, updated_at

tasks
  id, topic_id, topic_agent_id, sub_agent_id, title, description,
  status (pending|in_progress|passed|failed|escalated),
  retry_count (default 0, max 3), created_at, updated_at

task_test_cases
  id, task_id, description, expected_output, result (pass|fail|pending),
  failure_reason, created_at

task_logs
  id, task_id, agent_type, agent_id, message, created_at

session_deltas
  id, topic_agent_id, session_number, changes_summary, created_at
  (retain last 10 per topic agent)
```

---

## Laravel Responsibilities

### Backend

Build a RESTful API consumed by both the Python agent layer and the frontend dashboard.

**Endpoints required:**

```
# Parent agent
GET    /api/parent-agent
PUT    /api/parent-agent

# Topic summaries (parent level — quick summaries)
GET    /api/parent-agent/topic-summaries
PUT    /api/parent-agent/topic-summaries/{topic_id}

# Topics
GET    /api/topics
POST   /api/topics
GET    /api/topics/{id}
PUT    /api/topics/{id}

# Topic agents
POST   /api/topics/{topic_id}/agent
GET    /api/topics/{topic_id}/agent
PUT    /api/topics/{topic_id}/agent
PUT    /api/topics/{topic_id}/agent/summary   # update detailed summary

# Sub-agents
GET    /api/topics/{topic_id}/sub-agents
POST   /api/topics/{topic_id}/sub-agents
GET    /api/sub-agents/{id}
PUT    /api/sub-agents/{id}                    # update soul/identity/personality

# Tasks
GET    /api/topics/{topic_id}/tasks
POST   /api/topics/{topic_id}/tasks
GET    /api/tasks/{id}
PUT    /api/tasks/{id}                         # update status, retry_count
POST   /api/tasks/{id}/escalate                # mark as escalated, notify user

# Test cases
POST   /api/tasks/{task_id}/test-cases
GET    /api/tasks/{task_id}/test-cases
PUT    /api/test-cases/{id}                    # record pass/fail

# Logs
POST   /api/tasks/{task_id}/logs
GET    /api/tasks/{task_id}/logs

# Session deltas
POST   /api/topics/{topic_id}/agent/session-deltas
GET    /api/topics/{topic_id}/agent/session-deltas   # returns last 10
```

### Frontend Dashboard (Laravel Blade or Inertia + Vue)

Build a visual dashboard at the root domain with the following pages:

**Home / Overview**
- Cards for each topic showing: title, status, quick summary, last update
- Global activity feed (recent task completions, escalations, failures)

**Topic Detail Page** (`/topics/{id}`)
- Topic title, description, directory path
- Topic agent info: model, personality summary
- Detailed topic summary (full text, formatted)
- Task list with status badges (pending / in progress / passed / failed / escalated)
- Sub-agent roster: name, skills, personality summary
- Session delta history (last 10 sessions)

**Agent Profile Page** (`/agents/{type}/{id}`)
- Displays soul, identity, and personality for any agent
- Task history and performance metrics (pass rate, retry rate)

**Task Detail Page** (`/tasks/{id}`)
- Full task description
- Test cases and results
- Retry history
- Full log timeline

**Topic Creation Wizard** (`/topics/create`) — 7-step UI wizard:
1. Set topic title
2. Set topic description
3. Set topic directory path
4. Create topic agent (select model and provider)
5. Set up topic agent (soul, identity, personality)
6. Create sub-agents (add one or more, select model per agent)
7. Set up each sub-agent (skills, tools, soul, identity, personality)

Each step saves to the database before proceeding to the next.

**Escalation Inbox** (`/escalations`)
- Lists all tasks escalated to the user (retry count hit 3)
- Shows failure context, test case results, last instructions given
- User can: redefine the task, mark as skipped, or abort the topic

---

## Python Responsibilities

### Project Structure

```
antigravity-python/
├── config/
│   ├── settings.py          # global env config (API keys, URLs)
│   └── providers.py         # per-agent provider factory
├── agents/
│   ├── base_agent.py        # shared agent class
│   ├── parent_agent.py
│   ├── topic_agent.py
│   └── sub_agent.py
├── communication/
│   ├── agent_bus.py         # inter-agent message routing
│   └── user_notifier.py     # escalation and completion notifications
├── api/
│   ├── main.py              # FastAPI entrypoint
│   └── routes/
│       ├── parent.py
│       ├── topics.py
│       └── tasks.py
├── tools/
│   ├── tool_registry.py     # available tools sub-agents can use
│   └── ...                  # individual tool modules
├── tests/
└── .env
```

### Per-Agent Provider Design

**Each agent carries its own `provider` and `model` stored in the database.** There is no global `LLM_PROVIDER` switch. A parent agent can run on Nvidia, a topic agent on Ollama, and a sub-agent on Claude — all at the same time, within the same running system.

The `provider` and `model` fields are set during agent creation (steps 4–7 of the topic creation wizard) and stored in the `parent_agent`, `topic_agents`, and `sub_agents` tables. The Python layer reads these fields from the database when instantiating each agent and builds the correct client on the fly.

#### Supported providers

| Provider key | Endpoint | Auth |
|---|---|---|
| `ollama` | `http://localhost:11434/v1` | None (pass `"ollama"` as key) |
| `nvidia` | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` env var |
| `claude` | `https://api.anthropic.com/v1` | `ANTHROPIC_API_KEY` env var |
| `openai` | `https://api.openai.com/v1` | `OPENAI_API_KEY` env var |

All providers expose an OpenAI-compatible chat completions interface. Claude is accessed via Anthropic's OpenAI-compatible endpoint so the same `openai` Python SDK works across all four — no provider-specific SDKs needed.

```python
# config/settings.py
import os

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
```

```python
# config/providers.py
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
```

### Base Agent Class

Each agent loads its own `provider` and `model` from its database record, then calls `get_client(self.provider)`. No agent ever reads a global provider setting.

```python
# agents/base_agent.py
from abc import ABC, abstractmethod
from config.providers import get_client
from config.settings import LARAVEL_API
import httpx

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
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_message},
            ],
        )
        return response.choices[0].message.content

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
```

#### Worked example — mixed provider setup

```python
# This is what happens at runtime when agents have different providers in the DB:

# Parent agent record in DB: provider="nvidia", model="meta/llama-3.1-70b-instruct"
parent = ParentAgent("parent-001")
# → self.client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=NVIDIA_KEY)

# Topic agent record in DB: provider="ollama", model="llama3"
topic = TopicAgent("topic-agent-42", topic_id="topic-07")
# → self.client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

# Sub-agent record in DB: provider="claude", model="claude-sonnet-4-6"
sub = SubAgent("sub-agent-99")
# → self.client = OpenAI(base_url="https://api.anthropic.com/v1", api_key=ANTHROPIC_KEY)

# All three call .think() identically — the provider difference is invisible to the caller
```

### Provider Selection in the Creation Wizard

In **Step 4** (create topic agent) and **Steps 6–7** (create/set up sub-agents), the Laravel frontend wizard must present a provider dropdown and a model text field. These are saved directly to the `provider` and `model` columns of the relevant agent table. The Python layer never needs to be reconfigured — it always reads from the database.

The wizard provider dropdown should offer:
- `ollama` — Local (Ollama)
- `nvidia` — Nvidia Cloud
- `claude` — Anthropic Claude
- `openai` — OpenAI

When `ollama` is selected, the model field should default to the value of `OLLAMA_MODEL` from the environment. For cloud providers, display a curated list of known models but allow free-text entry for future models.

### Parent Agent

```python
# agents/parent_agent.py
from agents.base_agent import BaseAgent
import httpx

class ParentAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "parent-agent")

    def route_prompt(self, user_prompt: str) -> dict:
        summaries = httpx.get(f"{LARAVEL_API}/parent-agent/topic-summaries").json()
        system = self._build_routing_prompt(summaries)
        decision = self.think(system, user_prompt)
        return self._parse_routing_decision(decision)

    def assign_task(self, topic_id: str, task_description: str):
        httpx.post(f"{LARAVEL_API}/topics/{topic_id}/tasks", json={
            "title": "User-assigned task",
            "description": task_description,
            "status": "pending",
        })

    def notify_user(self, message: str, topic_id: str):
        # Trigger notification via Laravel (websocket, email, etc.)
        httpx.post(f"{LARAVEL_API}/notifications", json={
            "message": message,
            "topic_id": topic_id,
        })

    def handle(self, payload: dict) -> dict:
        route = self.route_prompt(payload["prompt"])
        if route["is_new_topic"]:
            return {"action": "create_topic_wizard"}
        return {"action": "assign_task", "topic_id": route["topic_id"]}
```

### Topic Agent

```python
# agents/topic_agent.py
from agents.base_agent import BaseAgent
import httpx

MAX_RETRIES = 3

class TopicAgent(BaseAgent):
    def __init__(self, agent_id: str, topic_id: str):
        super().__init__(agent_id, "topic-agents")
        self.topic_id = topic_id

    def assign_to_sub_agent(self, task: dict):
        sub_agents = httpx.get(
            f"{LARAVEL_API}/topics/{self.topic_id}/sub-agents"
        ).json()
        system = self._build_assignment_prompt(sub_agents, task)
        decision = self.think(system, task["description"])
        chosen_sub_agent_id = self._parse_assignment(decision)
        httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
            "sub_agent_id": chosen_sub_agent_id,
            "status": "in_progress",
        })
        return chosen_sub_agent_id

    def run_tests(self, task_id: str) -> bool:
        test_cases = httpx.get(f"{LARAVEL_API}/tasks/{task_id}/test-cases").json()
        all_pass = True
        for tc in test_cases:
            result = self._evaluate_test(tc)
            httpx.put(f"{LARAVEL_API}/test-cases/{tc['id']}", json=result)
            if result["result"] == "fail":
                all_pass = False
        return all_pass

    def handle_failure(self, task: dict):
        retry_count = task["retry_count"] + 1
        if retry_count >= MAX_RETRIES:
            httpx.post(f"{LARAVEL_API}/tasks/{task['id']}/escalate", json={
                "reason": "Max retries reached",
                "retry_count": retry_count,
            })
            return
        diagnosis = self.think(
            self._build_failure_prompt(task),
            "Diagnose the failure and give the sub-agent new instructions."
        )
        httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
            "retry_count": retry_count,
            "description": diagnosis,
            "status": "pending",
        })

    def update_summary(self, pivot_reason: str):
        current = self.identity.get("detailed_summary", "")
        new_summary = self.think(
            "You are updating a project summary. Keep it under 5000 characters.",
            f"Current summary:\n{current}\n\nPivot reason:\n{pivot_reason}"
        )
        httpx.put(f"{LARAVEL_API}/topics/{self.topic_id}/agent/summary", json={
            "detailed_summary": new_summary[:5000]
        })

    def handle(self, payload: dict) -> dict:
        task = payload["task"]
        sub_agent_id = self.assign_to_sub_agent(task)
        return {"sub_agent_id": sub_agent_id, "task_id": task["id"]}
```

### Sub-Agent

```python
# agents/sub_agent.py
from agents.base_agent import BaseAgent
from tools.tool_registry import ToolRegistry
import httpx

class SubAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "sub-agents")
        self.tools = ToolRegistry(self.identity.get("tools", []))

    def execute_task(self, task: dict) -> dict:
        system = self._build_execution_prompt()
        result = self.think(system, task["description"])
        self.log(task["id"], f"Completed: {result[:300]}")
        self._update_self_after_task(task, result)
        return {"summary": result, "task_id": task["id"]}

    def _update_self_after_task(self, task: dict, result: str):
        updated = self.think(
            "Based on this task result, update this agent's soul, identity, and personality. Return JSON only.",
            f"Task: {task['description']}\nResult: {result}\nCurrent identity: {self.identity}"
        )
        try:
            import json
            data = json.loads(updated)
            self.update_identity(data["soul"], data["identity"], data["personality"])
        except Exception:
            pass

    def handle(self, payload: dict) -> dict:
        return self.execute_task(payload["task"])
```

### FastAPI Entry Point

```python
# api/main.py
from fastapi import FastAPI
from api.routes import parent, topics, tasks

app = FastAPI(title="Antigravity Agent API")

app.include_router(parent.router, prefix="/agent/parent")
app.include_router(topics.router, prefix="/agent/topics")
app.include_router(tasks.router, prefix="/agent/tasks")
```

### Inter-Agent Message Bus

```python
# communication/agent_bus.py
from agents.parent_agent import ParentAgent
from agents.topic_agent import TopicAgent
from agents.sub_agent import SubAgent

class AgentBus:
    def dispatch_to_topic(self, topic_agent_id: str, topic_id: str, task: dict):
        agent = TopicAgent(topic_agent_id, topic_id)
        return agent.handle({"task": task})

    def dispatch_to_sub(self, sub_agent_id: str, task: dict):
        agent = SubAgent(sub_agent_id)
        return agent.handle({"task": task})

    def dispatch_to_parent(self, parent_agent_id: str, prompt: str):
        agent = ParentAgent(parent_agent_id)
        return agent.handle({"prompt": prompt})
```

---

## Environment Configuration

The `.env` file holds **credentials and URLs only** — it does not control which provider any agent uses. Provider and model selection is per-agent and stored in the database. Adding a new API key here makes that provider available; which agents actually use it is configured through the wizard UI.

```env
# .env (Python)

# Laravel API
LARAVEL_API_URL=http://localhost:8000/api

# Ollama (local) — base URL only; model is stored per-agent in the DB
OLLAMA_BASE_URL=http://localhost:11434/v1

# Nvidia cloud
NVIDIA_API_KEY=your_nvidia_api_key_here

# Anthropic Claude
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here
```

```env
# .env (Laravel)
DB_CONNECTION=mysql
DB_DATABASE=antigravity
DB_USERNAME=root
DB_PASSWORD=

PYTHON_AGENT_API=http://localhost:8001
```

### How provider selection flows end-to-end

```
Wizard UI (Laravel)
  └─ User picks "nvidia" + "meta/llama-3.1-70b-instruct" for parent agent
       └─ Saved to parent_agent.provider = "nvidia", parent_agent.model = "meta/llama-3.1-70b-instruct"

  └─ User picks "ollama" + "llama3" for topic agent
       └─ Saved to topic_agents.provider = "ollama", topic_agents.model = "llama3"

  └─ User picks "claude" + "claude-sonnet-4-6" for sub-agent
       └─ Saved to sub_agents.provider = "claude", sub_agents.model = "claude-sonnet-4-6"

Python runtime (BaseAgent.__init__)
  └─ Loads agent record from Laravel API
  └─ self.provider = record["provider"]   ← from DB
  └─ self.model    = record["model"]       ← from DB
  └─ self.client   = get_client(self.provider)  ← builds correct OpenAI-compatible client
  └─ self.think()  uses self.client + self.model — zero provider-specific code in agents
```

No Python files need to be changed when switching providers. Adding a new provider requires only adding it to `PROVIDER_CREDENTIALS` in `config/settings.py` and adding its API key to `.env`.

---

## Topic Summary Rules (enforced in code)

| Level | Owner | Max length | Updated when |
|---|---|---|---|
| Quick summary | Parent agent | No hard limit, keep concise | After every task completion |
| Detailed summary | Topic agent | 5,000 characters (hard cap) | Pivot points only |
| Session deltas | Topic agent | Last 10 sessions retained | Every session end |

The topic agent must trim its detailed summary to 5,000 characters before writing. The Laravel API endpoint `PUT /api/topics/{id}/agent/summary` should enforce this at the database level via a model observer or validation rule.

---

## Retry and Escalation Rules (enforced in code)

- `retry_count` starts at 0 on task creation
- Each failed test run increments `retry_count` by 1 and triggers topic agent redirection
- When `retry_count` reaches 3, the task is escalated: status set to `escalated`, parent agent notified, user notified via the escalation inbox
- User options on escalation: **Redefine** (resets retry_count, updates description), **Skip** (marks task skipped), **Abort** (cancels the topic pipeline)

---

## Build Order

1. Set up Laravel project, migrations, and database schema (include `provider` and `model` columns on all agent tables)
2. Build Laravel API endpoints (no auth needed initially)
3. Set up Python FastAPI project; implement `config/settings.py` and `config/providers.py` with the per-agent client factory
4. Implement `BaseAgent` — ensure it reads `provider` and `model` from its DB record and calls `get_client(self.provider)`
5. Implement `ParentAgent`, `TopicAgent`, `SubAgent`
6. Build `AgentBus` and wire FastAPI routes to agent dispatch
7. Build the Laravel frontend dashboard (read-only first)
8. Build the 7-step topic creation wizard — **Steps 4 and 6 must include provider dropdown + model field** so each agent gets its own provider stored to the DB
9. Build the escalation inbox
10. Add real-time updates (Laravel Echo + websockets or polling) for task status
11. Integration test: configure parent on Nvidia, topic agent on Ollama, one sub-agent on Claude — verify all three run simultaneously without conflict