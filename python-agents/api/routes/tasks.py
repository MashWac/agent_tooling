from fastapi import APIRouter
from pydantic import BaseModel
from communication.agent_bus import AgentBus

router = APIRouter()
bus = AgentBus()

class SubAgentTaskDispatch(BaseModel):
    sub_agent_id: str
    task: dict

@router.post("/dispatch")
def dispatch_task_to_sub(payload: SubAgentTaskDispatch):
    result = bus.dispatch_to_sub(payload.sub_agent_id, payload.task)
    return {"status": "success", "data": result}
