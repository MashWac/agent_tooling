from fastapi import APIRouter
from pydantic import BaseModel
from communication.agent_bus import AgentBus

router = APIRouter()
bus = AgentBus()

class ParentPrompt(BaseModel):
    prompt: str
    parent_agent_id: str

@router.post("/prompt")
def handle_prompt(payload: ParentPrompt):
    result = bus.dispatch_to_parent(payload.parent_agent_id, payload.prompt)
    return {"status": "success", "data": result}
