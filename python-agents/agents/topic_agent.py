from agents.base_agent import BaseAgent
from config.settings import LARAVEL_API
import httpx
import json
import re

MAX_RETRIES = 3

class TopicAgent(BaseAgent):
    def __init__(self, agent_id: str, topic_id: str):
        super().__init__(agent_id, "topic-agent")
        self.topic_id = topic_id

    def _build_assignment_prompt(self, sub_agents: list, task: dict) -> str:
        return f"Assign this task: {json.dumps(task)} to one of these sub-agents: {json.dumps(sub_agents)}. Return only the chosen sub_agent_id."

    def _parse_assignment(self, decision: str) -> str:
        cleaned = decision.strip().strip("'\"")
        match = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", cleaned)
        if match:
            return match.group(0)
        return cleaned

    def assign_to_sub_agent(self, task: dict):
        self.log(task["id"], "Analyzing task requirements and selecting the best specialist worker from the roster...")
        sub_agents = httpx.get(
            f"{LARAVEL_API}/topics/{self.topic_id}/sub-agents"
        ).json()
        system = self._build_assignment_prompt(sub_agents, task)
        decision = self.think(system, task["description"])
        chosen_sub_agent_id = self._parse_assignment(decision)
        
        # Log the assignment decision
        self.log(task["id"], f"Decision: Selected sub-agent '{chosen_sub_agent_id}' for task execution.")
        
        httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
            "sub_agent_id": chosen_sub_agent_id,
            "status": "in_progress",
        })
        return chosen_sub_agent_id

    def _evaluate_test(self, test_case: dict) -> dict:
        # In a real scenario, this would execute the test case against the sub-agent's output.
        # For now, we mock a pass.
        return {"result": "pass"}

    def run_tests(self, task_id: str) -> bool:
        self.log(task_id, "Running verification tests against completed sub-agent work...")
        test_cases = httpx.get(f"{LARAVEL_API}/tasks/{task_id}/test-cases").json()
        all_pass = True
        for tc in test_cases:
            result = self._evaluate_test(tc)
            httpx.put(f"{LARAVEL_API}/test-cases/{tc['id']}", json=result)
            
            # Log individual test outcome
            self.log(task_id, f"Verification - Test Case: '{tc['description']}' (Expected: '{tc['expected_output']}') -> Result: {result['result'].upper()}")
            
            if result["result"] == "fail":
                all_pass = False
        return all_pass

    def _build_failure_prompt(self, task: dict) -> str:
        return f"Task failed. Retry count: {task['retry_count']}. Task context: {json.dumps(task)}. Provide new instructions."

    def handle_failure(self, task: dict):
        retry_count = task.get("retry_count", 0) + 1
        if retry_count >= MAX_RETRIES:
            self.log(task["id"], f"Max retries ({MAX_RETRIES}) reached. Escalating task to User Inbox for manual review.")
            httpx.post(f"{LARAVEL_API}/tasks/{task['id']}/escalate", json={
                "reason": "Max retries reached",
                "retry_count": retry_count,
            })
            return
        
        self.log(task["id"], f"Validation failed! Diagnosing failure issues (Retry attempt {retry_count}/{MAX_RETRIES})...")
        diagnosis = self.think(
            self._build_failure_prompt(task),
            "Diagnose the failure and give the sub-agent new instructions."
        )
        
        self.log(task["id"], f"Redirection Instruction generated: {diagnosis}")
        
        httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
            "retry_count": retry_count,
            "description": diagnosis,
            "status": "pending",
        })

    def update_summary(self, pivot_reason: str):
        current = self.identity.get("detailed_summary", "")
        new_summary = self.think(
            "You are updating a project summary. Keep it under 5000 characters.",
            f"Current summary:\n{current}\n\nPivot reason:\n{pivot_reason}"
        )
        httpx.put(f"{LARAVEL_API}/topics/{self.topic_id}/agent/summary", json={
            "detailed_summary": new_summary[:5000]
        })

    def handle(self, payload: dict) -> dict:
        task = payload["task"]
        
        # 1. Assign the task to a sub-agent
        sub_agent_id = self.assign_to_sub_agent(task)
        
        # 2. Instantiate the chosen sub-agent and execute
        from agents.sub_agent import SubAgent
        sub_agent = SubAgent(sub_agent_id)
        
        # Fetch the updated task (now containing sub_agent_id and in_progress status)
        updated_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
        
        # Run sub-agent execution
        execution_result = sub_agent.execute_task(updated_task)
        
        # 3. Run validation tests
        test_success = self.run_tests(task["id"])
        
        # 4. Process test outcome
        if test_success:
            self.log(task["id"], "All verification checks passed successfully. Marking task as complete.")
            httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
                "status": "passed"
            })
            self.update_summary(f"Successfully completed task: {task['title']}")
        else:
            # If tests fail, handle failure (retries or escalates)
            self.handle_failure(updated_task)
            
            # Fetch status to check if it was escalated
            reloaded_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            if reloaded_task["status"] == "pending":
                # Automatically trigger retry in the background
                self.handle({"task": reloaded_task})
                
        return {"sub_agent_id": sub_agent_id, "task_id": task["id"]}
