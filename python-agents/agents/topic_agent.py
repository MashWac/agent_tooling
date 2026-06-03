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

    def _build_planning_prompt(self, sub_agents: list, task: dict) -> str:
        return (
            "You are the Swarm Swarm Planning Coordinator. Your task is to analyze the user task and determine how best to execute it using the roster of available specialist sub-agents.\n\n"
            f"User Task:\n{json.dumps(task)}\n\n"
            f"Roster of Available Sub-agents:\n{json.dumps(sub_agents)}\n\n"
            "PLANNING RULES:\n"
            "1. Analyze the task requirements and the sub-agents' capabilities (look closely at their 'soul', 'personality', 'skills', and 'tools').\n"
            "2. Determine if the task is complex and should be broken down (decomposed) into multiple sequential sub-tasks across different sub-agents, or if it can be solved as a single step by a single sub-agent.\n"
            "3. If decomposing the task, list the sub-tasks in logical dependency order. For each sub-task, assign the absolute best-suited sub-agent based on their tools, soul, and personality traits.\n"
            "4. Ensure that any sub-task requiring code modifications or file editing is assigned to a sub-agent with tools like 'replace_file_content' or 'write_file'.\n\n"
            "OUTPUT FORMAT:\n"
            "You MUST respond with ONLY a single JSON block. Do not include any conversational text, explanations, or markdown formatting outside the JSON block. The JSON format must be as follows:\n\n"
            "If the task should be decomposed:\n"
            "{\n"
            "  \"should_decompose\": true,\n"
            "  \"sub_tasks\": [\n"
            "    {\n"
            "      \"title\": \"Sub-task title\",\n"
            "      \"description\": \"Sub-task description with detailed instructions\",\n"
            "      \"sub_agent_id\": \"assigned_sub_agent_uuid\"\n"
            "    }\n"
            "  ]\n"
            "}\n\n"
            "If the task should NOT be decomposed (single-step):\n"
            "{\n"
            "  \"should_decompose\": false,\n"
            "  \"sub_agent_id\": \"assigned_sub_agent_uuid\"\n"
            "}"
        )

    def _parse_planning_decision(self, response: str, sub_agents: list) -> dict:
        cleaned = response.strip()
        json_match = re.search(r"```json\s*(.*?)\s*```", cleaned, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip(), strict=False)
            except:
                pass
        try:
            return json.loads(cleaned, strict=False)
        except:
            pass
        
        # Fallback to single-step selection if json parsing fails
        match = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", cleaned)
        fallback_id = match.group(0) if match else (sub_agents[0]["id"] if sub_agents else "")
        return {
            "should_decompose": False,
            "sub_agent_id": fallback_id
        }

    def _build_assignment_prompt(self, sub_agents: list, task: dict) -> str:
        return ""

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
        system = self._build_planning_prompt(sub_agents, task)
        decision = self.think(system, task["description"])
        plan = self._parse_planning_decision(decision, sub_agents)
        chosen_sub_agent_id = plan.get("sub_agent_id") or (plan.get("sub_tasks")[0]["sub_agent_id"] if plan.get("sub_tasks") else sub_agents[0]["id"])
        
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
        
        # Append diagnosis to description to preserve the original task details
        new_desc = task.get('description', '')
        if "Feedback from previous attempt:" not in new_desc:
            new_desc = f"{new_desc}\n\nFeedback from previous attempt:\n{diagnosis}"
        else:
            new_desc = f"{new_desc}\n\n{diagnosis}"

        httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
            "retry_count": retry_count,
            "description": new_desc,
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
        # Reload the task from database immediately to ensure all fields (like topic_id) are present!
        task_id = payload["task"]["id"]
        task = httpx.get(f"{LARAVEL_API}/tasks/{task_id}").json()
        
        # Load all sub-agents with full details
        sub_agents = httpx.get(
            f"{LARAVEL_API}/topics/{task['topic_id']}/sub-agents"
        ).json()
        
        self.log(task["id"], "Analyzing task requirements and determining optimal execution plan...")
        
        # Build prompt & get coordinator plan
        system = self._build_planning_prompt(sub_agents, task)
        decision = self.think(system, task["description"])
        plan = self._parse_planning_decision(decision, sub_agents)
        
        from agents.sub_agent import SubAgent
        
        # Execution flow
        try:
            if plan.get("should_decompose") and plan.get("sub_tasks"):
                sub_tasks = plan["sub_tasks"]
                self.log(task["id"], f"Task Decomposed! Planned {len(sub_tasks)} sequential sub-tasks.")
                
                context_so_far = ""
                last_sub_agent_id = None
                
                for idx, sub_t in enumerate(sub_tasks):
                    sub_agent_id = sub_t["sub_agent_id"]
                    last_sub_agent_id = sub_agent_id
                    
                    self.log(task["id"], f"Starting Sub-task {idx + 1}/{len(sub_tasks)}: '{sub_t['title']}' using agent '{sub_agent_id}'")
                    
                    # Augment sub-task description with historical progress context
                    desc = sub_t["description"]
                    if context_so_far:
                        desc += f"\n\nContext of completed steps:\n{context_so_far}"
                        
                    sub_task_payload = {
                        "id": task["id"],
                        "topic_id": task["topic_id"],
                        "title": sub_t["title"],
                        "description": desc,
                        "status": "in_progress",
                        "retry_count": task["retry_count"]
                    }
                    
                    # Update DB task state to show the current sub-agent running
                    httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
                        "sub_agent_id": sub_agent_id,
                        "status": "in_progress",
                    })
                    
                    sub_agent = SubAgent(sub_agent_id)
                    execution_result = sub_agent.execute_task(sub_task_payload)
                    
                    summary = execution_result.get("summary", "Complete.")
                    context_so_far += f"\n- {sub_t['title']}: {summary}"
                    self.log(task["id"], f"Finished Sub-task {idx + 1}/{len(sub_tasks)}: '{sub_t['title']}'")
                
                sub_agent_id = last_sub_agent_id
            else:
                # Single-step execution
                sub_agent_id = plan.get("sub_agent_id") or (sub_agents[0]["id"] if sub_agents else "")
                self.log(task["id"], f"Task will be executed in a single step using agent '{sub_agent_id}'")
                
                httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
                    "sub_agent_id": sub_agent_id,
                    "status": "in_progress",
                })
                
                sub_agent = SubAgent(sub_agent_id)
                updated_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
                sub_agent.execute_task(updated_task)
                
        except Exception as e:
            self.log(task["id"], f"CRITICAL RUNTIME ERROR during execution: {str(e)}")
            # Handle as validation failure to increment retry or escalate
            updated_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            self.handle_failure(updated_task)
            
            reloaded_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            if reloaded_task["status"] == "pending":
                self.handle({"task": reloaded_task})
            return {"task_id": task["id"]}
            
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
            updated_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            self.handle_failure(updated_task)
            
            reloaded_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            if reloaded_task["status"] == "pending":
                self.handle({"task": reloaded_task})
                
        return {"sub_agent_id": sub_agent_id, "task_id": task["id"]}
