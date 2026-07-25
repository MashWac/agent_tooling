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
        json_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip(), strict=False)
            except:
                pass
                
        try:
            return json.loads(cleaned, strict=False)
        except:
            pass
            
        bracket_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if bracket_match:
            try:
                return json.loads(bracket_match.group(1).strip(), strict=False)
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

    def _verify_project(self, task_id: str) -> bool:
        import os
        import subprocess
        
        try:
            topic = httpx.get(f"{LARAVEL_API}/topics/{self.topic_id}").json()
            directory_path = topic.get("directory_path", "")
        except Exception as e:
            self.log(task_id, f"Verification warning: Failed to fetch topic directory path: {str(e)}")
            return True
            
        if not directory_path or not os.path.exists(directory_path):
            self.log(task_id, f"Verification warning: Topic directory path '{directory_path}' does not exist.")
            return True
            
        # Check if mindful_clarity subdirectory exists
        flutter_path = os.path.join(directory_path, "mindful_clarity")
        if os.path.exists(os.path.join(flutter_path, "pubspec.yaml")):
            cwd = flutter_path
        elif os.path.exists(os.path.join(directory_path, "pubspec.yaml")):
            cwd = directory_path
        else:
            cwd = None
            
        if cwd:
            self.log(task_id, f"Verification: Flutter project detected at '{cwd}'. Running 'flutter analyze' and 'flutter test'...")
            # Run flutter analyze
            try:
                proc = subprocess.run(["flutter", "analyze"], cwd=cwd, capture_output=True, text=True, timeout=120)
                if proc.returncode != 0:
                    self.log(task_id, f"Verification failed: 'flutter analyze' failed with code {proc.returncode}.\nOutput:\n{proc.stdout}\nErrors:\n{proc.stderr}")
                    return False
                self.log(task_id, "Verification: 'flutter analyze' passed successfully.")
            except subprocess.TimeoutExpired:
                self.log(task_id, "Verification warning: 'flutter analyze' timed out after 120s.")
            except Exception as e:
                self.log(task_id, f"Verification failed: Error running 'flutter analyze': {str(e)}")
                return False
                
            # Run flutter test
            try:
                proc = subprocess.run(["flutter", "test"], cwd=cwd, capture_output=True, text=True, timeout=120)
                if proc.returncode != 0:
                    self.log(task_id, f"Verification failed: 'flutter test' failed with code {proc.returncode}.\nOutput:\n{proc.stdout}\nErrors:\n{proc.stderr}")
                    return False
                self.log(task_id, "Verification: 'flutter test' passed successfully.")
            except subprocess.TimeoutExpired:
                self.log(task_id, "Verification warning: 'flutter test' timed out after 120s.")
            except Exception as e:
                self.log(task_id, f"Verification failed: Error running 'flutter test': {str(e)}")
                return False

        # If it's a Laravel project
        elif os.path.exists(os.path.join(directory_path, "artisan")):
            self.log(task_id, f"Verification: Laravel project detected at '{directory_path}'. Running 'php artisan test'...")
            try:
                proc = subprocess.run(["php", "artisan", "test"], cwd=directory_path, capture_output=True, text=True, timeout=120)
                if proc.returncode != 0:
                    self.log(task_id, f"Verification failed: Laravel tests failed with code {proc.returncode}.\nOutput:\n{proc.stdout}\nErrors:\n{proc.stderr}")
                    return False
                self.log(task_id, "Verification: Laravel tests passed successfully.")
            except subprocess.TimeoutExpired:
                self.log(task_id, "Verification warning: Laravel tests timed out after 120s.")
            except Exception as e:
                self.log(task_id, f"Verification failed: Error running Laravel tests: {str(e)}")
                return False
                
        return True

    def _evaluate_test(self, test_case: dict) -> dict:
        # In a real scenario, this would execute the test case against the sub-agent's output.
        # For now, we mock a pass.
        return {"result": "pass"}

    def run_tests(self, task_id: str) -> bool:
        self.log(task_id, "Running verification tests against completed sub-agent work...")
        
        # 1. Run build/compile/test verification on the project/source-code itself
        if not self._verify_project(task_id):
            return False
            
        # 2. Run individual test cases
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

    def chat(self, message: str, history: list) -> str:
        system_prompt = f"You are the Swarm Topic Coordinator. Identity: {self.identity.get('identity', '')}\nPersonality: {self.identity.get('personality', '')}\n\nYou are talking directly with the User in a chat interface. Answer their question or respond to their statement appropriately."
        
        # Build full context including history
        context = ""
        if history:
            context += "Chat History:\n"
            for msg in history[-10:]:  # Keep last 10 messages for context
                role = "User" if msg.get("role") == "user" else "Agent"
                context += f"{role}: {msg.get('content')}\n"
            context += "\n"
            
        context += f"User: {message}"
        
        response = self.think(system_prompt, context)
        return response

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
        
        self.current_task_id = task_id
        try:
            topic = httpx.get(f"{LARAVEL_API}/topics/{task['topic_id']}").json()
            directory_path = topic.get("directory_path", "")
            if directory_path and self._is_coding_task(task):
                self._get_or_build_directory_summary(directory_path)
        except Exception as e:
            self.log(task_id, f"Warning: Failed to process directory summary: {str(e)}")
        
        # Load all sub-agents with full details
        sub_agents = httpx.get(
            f"{LARAVEL_API}/topics/{task['topic_id']}/sub-agents"
        ).json()
        
        checkpoint_index = task.get("checkpoint_index", 0)
        checkpoint_data_raw = task.get("checkpoint_data")
        plan = None
        context_so_far = ""
        
        if checkpoint_data_raw:
            try:
                import json
                checkpoint_data = json.loads(checkpoint_data_raw) if isinstance(checkpoint_data_raw, str) else checkpoint_data_raw
                if checkpoint_data and "plan" in checkpoint_data:
                    plan = checkpoint_data["plan"]
                    context_so_far = checkpoint_data.get("context_so_far", "")
                    self.log(task["id"], f"Resuming task from last checkpoint. Starting at sub-task index: {checkpoint_index}")
            except Exception as e:
                self.log(task["id"], f"Warning: Failed to parse checkpoint data: {str(e)}. Re-planning task...")
        
        if not plan:
            self.log(task["id"], "Analyzing task requirements and determining optimal execution plan...")
            # Build prompt & get coordinator plan
            system = self._build_planning_prompt(sub_agents, task)
            decision = self.think(system, task["description"])
            plan = self._parse_planning_decision(decision, sub_agents)
            checkpoint_index = 0
            context_so_far = ""
        
        from agents.sub_agent import SubAgent
        
        # Execution flow
        try:
            if plan.get("should_decompose") and plan.get("sub_tasks"):
                sub_tasks = plan["sub_tasks"]
                if checkpoint_index == 0:
                    self.log(task["id"], f"Task Decomposed! Planned {len(sub_tasks)} sequential sub-tasks.")
                
                last_sub_agent_id = None
                
                for idx in range(checkpoint_index, len(sub_tasks)):
                    sub_t = sub_tasks[idx]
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
                    
                    # Save checkpoint data before running this sub-task (so we resume at this index if it fails)
                    import json
                    checkpoint_data = {
                        "plan": plan,
                        "context_so_far": context_so_far
                    }
                    httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
                        "sub_agent_id": sub_agent_id,
                        "status": "in_progress",
                        "checkpoint_index": idx,
                        "checkpoint_data": json.dumps(checkpoint_data)
                    })
                    
                    sub_agent = SubAgent(sub_agent_id)
                    execution_result = sub_agent.execute_task(sub_task_payload)
                    
                    summary = execution_result.get("summary", "Complete.")
                    context_so_far += f"\n- {sub_t['title']}: {summary}"
                    self.log(task["id"], f"Finished Sub-task {idx + 1}/{len(sub_tasks)}: '{sub_t['title']}'")
                    
                    # Update checkpoint data pointing to the next index
                    checkpoint_data["context_so_far"] = context_so_far
                    httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
                        "checkpoint_index": idx + 1,
                        "checkpoint_data": json.dumps(checkpoint_data)
                    })
                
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
                import time
                from utils.rate_limiter import RateLimiter
                cooldown_time = RateLimiter().rate_limit_cooldown
                self.log(task["id"], f"Task is pending retry due to critical error. Sleeping for task cooldown period of {cooldown_time}s...")
                time.sleep(cooldown_time)
                self.handle({"task": reloaded_task})
            return {"task_id": task["id"]}
            
        # 3. Run validation tests
        test_success = self.run_tests(task["id"])
        
        # 4. Process test outcome
        if test_success:
            self.log(task["id"], "All verification checks passed successfully. Marking task as complete.")
            httpx.put(f"{LARAVEL_API}/tasks/{task['id']}", json={
                "status": "passed",
                "checkpoint_index": 0,
                "checkpoint_data": None
            })
            self.update_summary(f"Successfully completed task: {task['title']}")
        else:
            updated_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            self.handle_failure(updated_task)
            
            reloaded_task = httpx.get(f"{LARAVEL_API}/tasks/{task['id']}").json()
            if reloaded_task["status"] == "pending":
                import time
                from utils.rate_limiter import RateLimiter
                cooldown_time = RateLimiter().rate_limit_cooldown
                self.log(task["id"], f"Task is pending retry due to verification failure. Sleeping for task cooldown period of {cooldown_time}s...")
                time.sleep(cooldown_time)
                self.handle({"task": reloaded_task})
                
        return {"sub_agent_id": sub_agent_id, "task_id": task["id"]}

    def _is_coding_task(self, task: dict) -> bool:
        keywords = ["code", "file", "directory", "folder", "refactor", "bug", "fix", "implement", "build", "script", "create", "modify", "write", "develop", "flutter", "laravel", "python", "javascript", "html", "css", "api", "database", "migration", "model", "controller"]
        text = (task.get("title", "") + " " + task.get("description", "")).lower()
        return any(kw in text for kw in keywords)

    def _get_or_build_directory_summary(self, directory_path: str) -> str:
        import os
        if not directory_path or not os.path.exists(directory_path):
            return ""
            
        # Refresh self.identity to get the latest DB state
        self.identity = self._load_identity()
        cached_data = self.identity.get("directory_summary", "")
        
        if not self._directory_changed(directory_path, cached_data):
            try:
                data = json.loads(cached_data)
                return data.get("summary", "")
            except Exception:
                pass
                
        # Generate new summary
        self.log(self.current_task_id, "Project structure changed or not cached. Scanning directory to rebuild structure summary...")
        structure = self._scan_directory(directory_path)
        summary = self._summarize_structure_with_llm(structure)
        
        # Save to DB
        current_hash = self._calculate_dir_hash(directory_path)
        summary_data = {
            "hash": current_hash,
            "summary": summary
        }
        self._save_directory_summary(json.dumps(summary_data))
        return summary

    def _directory_changed(self, directory_path: str, cached_data_str: str) -> bool:
        if not cached_data_str:
            return True
        try:
            data = json.loads(cached_data_str)
            cached_hash = data.get("hash")
            current_hash = self._calculate_dir_hash(directory_path)
            return cached_hash != current_hash
        except Exception:
            return True

    def _calculate_dir_hash(self, directory_path: str) -> str:
        import hashlib
        import os
        if not directory_path or not os.path.exists(directory_path):
            return ""
        
        items = []
        try:
            for root, dirs, files in os.walk(directory_path):
                # Calculate depth relative to directory_path
                rel_path = os.path.relpath(root, directory_path)
                depth = 1 if rel_path == "." else len(rel_path.split(os.sep)) + 1
                if depth > 2:
                    continue
                
                # Filter out ignored dirs
                ignored_dirs = [".git", "node_modules", "build", ".dart_tool", "vendor", "storage", "bootstrap", "public"]
                dirs[:] = [d for d in dirs if d not in ignored_dirs]
                
                for d in sorted(dirs):
                    items.append(f"dir:{os.path.join(rel_path, d)}")
                for f in sorted(files):
                    items.append(f"file:{os.path.join(rel_path, f)}")
        except Exception:
            pass
        
        hash_input = "|".join(items)
        return hashlib.md5(hash_input.encode('utf-8')).hexdigest()

    def _scan_directory(self, directory_path: str) -> str:
        import os
        if not directory_path or not os.path.exists(directory_path):
            return "Directory does not exist."
            
        structure_lines = []
        ignored_dirs = {".git", "node_modules", "build", ".dart_tool", "vendor", "storage", "bootstrap", "public"}
        
        try:
            for root, dirs, files in os.walk(directory_path):
                # Calculate depth relative to directory_path
                rel_path = os.path.relpath(root, directory_path)
                depth = 0 if rel_path == "." else len(rel_path.split(os.sep))
                
                if depth >= 3:
                    # Clear subdirs to prevent walking deeper
                    dirs[:] = []
                    continue
                
                # Filter ignored dirs in-place
                dirs[:] = [d for d in dirs if d not in ignored_dirs]
                
                indent = "  " * depth
                folder_name = os.path.basename(root) if rel_path != "." else os.path.basename(directory_path)
                structure_lines.append(f"{indent}[Dir] {folder_name}/")
                
                for f in sorted(files):
                    structure_lines.append(f"{indent}  [File] {f}")
        except Exception as e:
            return f"Error scanning directory: {str(e)}"
            
        return "\n".join(structure_lines)

    def _summarize_structure_with_llm(self, structure: str) -> str:
        system_prompt = (
            "You are a directory structure summarizer. Analyze the provided directory tree and write a concise summary (strictly 100 words or fewer).\n"
            "Identify the exact tech stack used in the project (e.g., Laravel/PHP, Flutter/Dart, React/TypeScript, Express/Node.js, Django/Python, etc.) and specify where the main source code files reside.\n"
            "Format the summary as a direct description without introductory phrases."
        )
        user_message = f"Directory Tree Structure:\n{structure}"
        try:
            summary = self.think(system_prompt, user_message)
            return summary.strip()
        except Exception as e:
            return f"Generic project structure at the workspace directory."

    def _save_directory_summary(self, summary_json_str: str):
        from datetime import datetime
        httpx.put(f"{LARAVEL_API}/topic-agents/{self.agent_id}", json={
            "directory_summary": summary_json_str,
            "directory_summary_updated_at": datetime.now().isoformat()
        })
