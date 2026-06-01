from agents.base_agent import BaseAgent
from tools.tool_registry import ToolRegistry
from config.settings import LARAVEL_API
import httpx
import json
import re

class SubAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "sub-agent")
        self.tools = ToolRegistry(self.identity.get("tools", []))

    def think_history(self, messages: list) -> str:
        """Helper to send the entire message conversation history to the model."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
        )
        return response.choices[0].message.content

    def _build_execution_system_prompt(self, directory_path: str) -> str:
        available_tools = self.tools.get_available_tools()
        return f"""You are a specialist software development sub-agent.
Your goal is to execute the user's task by editing the codebase files directly.
The project codebase is located at directory path: {directory_path}

CRITICAL: You are running in a live production environment and have full access to read, write, and execute commands on files at directory path: {directory_path} using the provided tools.
You are NOT simulated or offline. Do NOT return conceptual explanations or instructions for the user. You MUST modify the actual files in {directory_path} to implement the features or fixes.
Before declaring the task complete, you MUST use the tools to find, read, and write/replace the files.

To interact with the environment, you MUST output exactly one JSON block wrapped in standard markdown JSON blocks:
```json
{{
  "tool": "tool_name",
  "args": {{
    "param1": "val1"
  }}
}}
```

Available tools for you:
1. `read_file`: args: {{"path": "absolute_file_path"}}
2. `write_file`: args: {{"path": "absolute_file_path", "content": "file_content"}}
3. `replace_file_content`: args: {{"path": "absolute_file_path", "target": "exact_code_to_find", "replacement": "new_code_to_replace"}}
4. `run_command`: args: {{"command": "shell_command_to_run", "cwd": "optional_working_directory"}}
5. `list_dir`: args: {{"path": "absolute_directory_path"}}
6. `grep_search`: args: {{"query": "pattern_to_search", "path": "absolute_directory_path"}}

Rules:
- You must begin by using `list_dir` or `grep_search` on the directory path `{directory_path}` to locate the source code files.
- Call only ONE tool per turn.
- Wait for the tool result to be returned by the system before taking another action.
- Every turn, you must output a tool call until you have fully completed the task and verified it.
- Once you have successfully edited the files and verified your changes, output the completion JSON block:
```json
{{
  "status": "complete",
  "summary": "Detailed description of what files you edited, why, and how you verified your changes."
}}
```
"""

    def execute_task(self, task: dict) -> dict:
        self.log(task["id"], f"Specialist worker activated. Retrieving project parameters...")
        
        # Fetch topic path
        try:
            topic = httpx.get(f"{LARAVEL_API}/topics/{task['topic_id']}").json()
            directory_path = topic.get("directory_path", "")
        except Exception:
            directory_path = ""

        system_prompt = self._build_execution_system_prompt(directory_path)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Task instructions:\n{task['description']}\n\nPlease proceed to implement this task."}
        ]

        self.log(task["id"], f"Starting ReAct tool-use execution loop (Allowed Tools: {self.tools.get_available_tools()})...")
        
        max_turns = 15
        final_summary = ""
        
        for turn in range(max_turns):
            self.log(task["id"], f"Worker thinking... (Turn {turn + 1}/{max_turns})")
            response_text = self.think_history(messages)
            
            # Try to extract a json block from the response
            json_block = None
            json_match = re.search(r"```json\s*(.*?)\s*```", response_text, re.DOTALL)
            if json_match:
                try:
                    json_block = json.loads(json_match.group(1).strip())
                except:
                    pass
            else:
                try:
                    # Try parsing entire response
                    json_block = json.loads(response_text.strip())
                except:
                    pass
            
            if json_block and isinstance(json_block, dict):
                # Case 1: Completion
                if json_block.get("status") == "complete":
                    final_summary = json_block.get("summary", response_text)
                    self.log(task["id"], f"Worker declared completion: {final_summary[:300]}")
                    break
                    
                # Case 2: Tool Call
                tool_name = json_block.get("tool")
                tool_args = json_block.get("args", {})
                if tool_name:
                    self.log(task["id"], f"Agent decided to invoke tool '{tool_name}' with args: {json.dumps(tool_args)}")
                    tool_result = self.tools.execute_tool(tool_name, tool_args)
                    self.log(task["id"], f"Tool Result: {tool_result[:500]}")
                    
                    # Feed back to message history
                    messages.append({"role": "assistant", "content": response_text})
                    messages.append({"role": "user", "content": f"Tool Result:\n{tool_result}"})
                    continue
            
            # Case 3: No structured block found or invalid JSON
            self.log(task["id"], "Worker output was not a valid JSON block inside ```json. Prompting to retry with correct format.")
            messages.append({"role": "assistant", "content": response_text})
            messages.append({"role": "user", "content": "Error: Your response must contain exactly one ```json block containing either a tool call (e.g. read_file, list_dir, grep_search, replace_file_content, run_command) or a completion status. You did not provide a valid JSON block. Remember to use the tools to inspect/find/edit the codebase files at the directory path, and make the requested edits. Repeat your thought process and output the JSON block."})
            continue
            
        else:
            self.log(task["id"], "Warning: Max execution turns reached. Terminating ReAct loop.")
            final_summary = "Max turns reached before completion."

        self._update_self_after_task(task, final_summary)
        return {"summary": final_summary, "task_id": task["id"]}

    def _update_self_after_task(self, task: dict, result: str):
        updated = self.think(
            "Based on this task result, update this agent's soul, identity, and personality. Return JSON only. Keys must be soul, identity, personality.",
            f"Task: {task['description']}\nResult: {result}\nCurrent identity: {self.identity}"
        )
        try:
            data = json.loads(updated)
            self.update_identity(data.get("soul", ""), data.get("identity", ""), data.get("personality", ""))
        except Exception:
            pass

    def handle(self, payload: dict) -> dict:
        return self.execute_task(payload["task"])
