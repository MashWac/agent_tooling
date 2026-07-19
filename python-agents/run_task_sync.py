import sys
import os

# Ensure the agent python code is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from communication.agent_bus import AgentBus
from utils.logger import setup_logging

setup_logging()

task = {
    "id": "019ecc52-cf99-73c6-bfb9-be59aebf968f",
    "topic_id": "019eb15a-772e-73a9-afbf-f5e4495b5890",
    "topic_agent_id": "019eb15b-b57c-70b0-b687-6ca78508ced0",
    "sub_agent_id": None,
    "description": "Here's our monthly income statement: total operating expenses are KSh 17,919 (server hosting KSh 4,919, employee wages KSh 5,000, advertising KSh 8,000), with zero current revenue. We have KSh 50,000 cash on hand and no debts. Given this, what are realistic ways to make this business profitable — including potential revenue streams, pricing strategies, and cost optimizations? Please prioritize recommendations by impact and ease of implementation. Use the summary of the project to understand what it is about.",
    "status": "pending",
    "retry_count": 0
}

bus = AgentBus()
print("Dispatching task to topic agent synchronously...")
try:
    result = bus.dispatch_to_topic("019eb15b-b57c-70b0-b687-6ca78508ced0", "019eb15a-772e-73a9-afbf-f5e4495b5890", task)
    print("Topic Agent Result:", result)
except Exception as e:
    import traceback
    traceback.print_exc()
