import sys
import os

# Ensure the agent python code is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from communication.agent_bus import AgentBus
from utils.logger import setup_logging

setup_logging()

task = {
    "id": "019eb17a-3f48-72c3-a8b0-daa60202e006",
    "topic_id": "019eb15a-772e-73a9-afbf-f5e4495b5890",
    "topic_agent_id": "019eb15b-b57c-70b0-b687-6ca78508ced0",
    "sub_agent_id": None,
    "description": "I need to know what are the market trends that relate to the automotive industry as relates to the braking system",
    "status": "pending",
    "retry_count": 0
}

bus = AgentBus()
print("Dispatching task to topic agent...")
try:
    result = bus.dispatch_to_topic("019eb15b-b57c-70b0-b687-6ca78508ced0", "019eb15a-772e-73a9-afbf-f5e4495b5890", task)
    print("Topic Agent Assignment Result:", result)
    print("Dispatching to Sub Agent...")
    
    # Ensure sub_agent_id is passed to the task
    task["sub_agent_id"] = result["sub_agent_id"]
    sub_result = bus.dispatch_to_sub(result["sub_agent_id"], task)
    
    print("Sub-Agent Task completed successfully!")
    print("Final Result:", sub_result)
except Exception as e:
    print("Task failed with exception:", e)
