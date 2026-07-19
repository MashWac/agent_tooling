from fastapi import APIRouter
from pydantic import BaseModel
import logging
from communication.agent_bus import AgentBus

logger = logging.getLogger(__name__)

router = APIRouter()
bus = AgentBus()

class SubAgentTaskDispatch(BaseModel):
    sub_agent_id: str
    task: dict

@router.post("/dispatch")
def dispatch_task_to_sub(payload: SubAgentTaskDispatch):
    task_id = payload.task.get('id')
    logger.info(f"Sub-agent {payload.sub_agent_id} received dispatch request for task {task_id}")
    result = bus.dispatch_to_sub(payload.sub_agent_id, payload.task)
    logger.info(f"Completed sub-agent dispatch for task {task_id}")
    return {"status": "success", "data": result}
