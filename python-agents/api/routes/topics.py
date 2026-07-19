from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import logging
from communication.agent_bus import AgentBus

logger = logging.getLogger(__name__)

router = APIRouter()
bus = AgentBus()

class TopicTaskDispatch(BaseModel):
    topic_agent_id: str
    topic_id: str
    task: dict

@router.post("/dispatch")
def dispatch_task(payload: TopicTaskDispatch, background_tasks: BackgroundTasks):
    task_id = payload.task.get('id')
    logger.info(f"Topic agent {payload.topic_agent_id} received dispatch request for task {task_id} (topic: {payload.topic_id})")
    background_tasks.add_task(
        bus.dispatch_to_topic,
        payload.topic_agent_id,
        payload.topic_id,
        payload.task
    )
    logger.info(f"Queued background task dispatch for task {task_id}")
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
    logger.info(f"Received chat request for topic {payload.topic_id} (agent: {payload.topic_agent_id})")
    from agents.topic_agent import TopicAgent
    agent = TopicAgent(payload.topic_agent_id, payload.topic_id)
    history_dicts = [{"role": msg.role, "content": msg.content} for msg in payload.history]
    response = agent.chat(payload.message, history_dicts)
    logger.info(f"Completed chat request for topic {payload.topic_id}")
    return {"status": "success", "response": response}
