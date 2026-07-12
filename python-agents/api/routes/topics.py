from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
from communication.agent_bus import AgentBus

router = APIRouter()
bus = AgentBus()

class TopicTaskDispatch(BaseModel):
    topic_agent_id: str
    topic_id: str
    task: dict

@router.post("/dispatch")
def dispatch_task(payload: TopicTaskDispatch, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        bus.dispatch_to_topic,
        payload.topic_agent_id,
        payload.topic_id,
        payload.task
    )
    return {"status": "success", "message": "Task dispatch queued in background"}

class ChatMessage(BaseModel):
    role: str
    content: str

class TopicChatPayload(BaseModel):
    topic_agent_id: str
    topic_id: str
    message: str
    history: Optional[List[ChatMessage]] = []

@router.post("/chat")
def chat_with_topic(payload: TopicChatPayload):
    from agents.topic_agent import TopicAgent
    agent = TopicAgent(payload.topic_agent_id, payload.topic_id)
    history_dicts = [{"role": msg.role, "content": msg.content} for msg in payload.history]
    response = agent.chat(payload.message, history_dicts)
    return {"status": "success", "response": response}
