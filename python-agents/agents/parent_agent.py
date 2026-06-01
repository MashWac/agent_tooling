from agents.base_agent import BaseAgent
from config.settings import LARAVEL_API
import httpx
import json

class ParentAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "parent-agent")

    def _build_routing_prompt(self, summaries: list) -> str:
        return f"You are the Parent Management Agent. Route the user's prompt to the correct topic based on these summaries: {json.dumps(summaries)}. Return JSON with 'is_new_topic' (bool) and 'topic_id' (string)."

    def _parse_routing_decision(self, decision: str) -> dict:
        try:
            return json.loads(decision)
        except:
            return {"is_new_topic": True, "topic_id": None}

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
