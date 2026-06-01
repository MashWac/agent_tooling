from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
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
