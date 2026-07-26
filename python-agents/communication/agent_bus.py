from agents.parent_agent import ParentAgent
from agents.topic_agent import TopicAgent
from agents.sub_agent import SubAgent

class AgentBus:
    def dispatch_to_topic(self, topic_agent_id: str, topic_id: str, task: dict):
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        try:
            agent = TopicAgent(topic_agent_id, topic_id)
            return agent.handle({"task": task})
        except Exception as e:
            logger.error(f"Error in background task dispatch_to_topic: {str(e)}\n{traceback.format_exc()}")
            raise

    def dispatch_to_sub(self, sub_agent_id: str, task: dict):
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        try:
            agent = SubAgent(sub_agent_id)
            return agent.handle({"task": task})
        except Exception as e:
            logger.error(f"Error in background task dispatch_to_sub: {str(e)}\n{traceback.format_exc()}")
            raise

    def dispatch_to_parent(self, parent_agent_id: str, prompt: str):
        agent = ParentAgent(parent_agent_id)
        return agent.handle({"prompt": prompt})
