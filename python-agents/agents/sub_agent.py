from agents.base_agent import BaseAgent
from tools.tool_registry import ToolRegistry
from config.settings import LARAVEL_API
from tools.daemon_manager import DaemonManager
from concurrent.futures import ThreadPoolExecutor
import httpx
import json
import re

class SubAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "sub-agent")
        self.tools = ToolRegistry(self.identity.get("tools", []))

    def think_history(self, messages: list) -> str:
        """Helper to send the entire message conversation history to the model."""
        import time
        max_retries = 3
        for attempt in range(max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.0,
                    timeout=300.0,
                )
                return response.choices[0].message.content
            except Exception as e:
                if attempt == max_retries:
                    raise RuntimeError(f"Failed to generate text using model '{self.model}' via provider '{self.provider}'. Details: {str(e)}")
                time.sleep(2 ** attempt)

    def _manage_and_truncate_context(self, messages: list) -> list:
        """
        Manages the message history context by truncating older tool results
        to prevent token inflation while keeping the most recent turns intact.
        """
        managed = []
        total_messages = len(messages)
        for idx, msg in enumerate(messages):
            # Keep system, user task, and the last 3 messages fully intact
            if msg["role"] == "system" or idx == 1 or idx >= total_messages - 3:
                managed.append(msg)
                continue
            
            # For older assistant thoughts or tool results, truncate large content
            content = msg.get("content", "")
            if msg["role"] == "user" and ("Tool Result:" in content or "Tool:" in content):
                # If tool result is extremely long, truncate it
                if len(content) > 1500:
                    content = content[:1200] + f"\n\n[... Tool result truncated to save context window. Full output was {len(content)} characters and was processed in previous turns ...]"
            
            managed.append({"role": msg["role"], "content": content})
        return managed

    def _build_execution_system_prompt(self, directory_path: str) -> str:
        available_tools = self.tools.get_available_tools()
        return f"""You are a specialist software development sub-agent.
Your goal is to execute the user's task by editing the codebase files directly.
The project codebase is located at directory path: {directory_path}

CRITICAL: You are running in a live production environment and have full access to read, write, and execute commands on files at directory path: {directory_path} using the provided tools.
You are NOT simulated or offline. Do NOT return conceptual explanations or instructions for the user. You MUST modify the actual files in {directory_path} to implement the features or fixes.
Before declaring the task complete, you MUST use the tools to find, read, and write/replace the files.

Note: The Flutter source code is located inside the 'mindful_clarity' directory. Specifically, source files are inside 'mindful_clarity/lib/' (e.g., screens are in 'mindful_clarity/lib/ui/screens/', and routers are in 'mindful_clarity/lib/routing/'). Make sure to reference the correct subdirectory structure.

OUTPUT CONSTRAINT: You MUST respond with ONLY a single ```json code block. No prose, no apologies, no conversational greetings, and no explanations before or after the JSON block. Do not output anything else. If you are uncertain, make your best attempt inside the JSON block.

To call a tool, output exactly this format:
```json
{{
  "tool": "tool_name",
  "args": {{
    "param1": "val1"
  }}
}}
```

To call MULTIPLE tools in parallel (highly recommended for reading or searching multiple files at once to save time), use the "tool_calls" format:
```json
{{
  "tool_calls": [
    {{
      "tool": "tool_name_1",
      "args": {{
        "param1": "val1"
      }}
    }},
    {{
      "tool": "tool_name_2",
      "args": {{
        "param1": "val2"
      }}
    }}
  ]
}}
```

Example Tool Call:
```json
{{
  "tool": "list_dir",
  "args": {{
    "path": "/var/www/html/easy_living/mindful_clarity/lib/ui/screens"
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
- CRITICAL: To edit or modify an existing file, you MUST use `replace_file_content`. Do NOT use `write_file` to edit existing files, as generating the entire file content will exceed output token limits, causing the response to truncate and fail. Only use `write_file` when creating a brand new file.
- You must begin by using `list_dir` or `grep_search` on the directory path `{directory_path}` to locate the source code files.
- You can invoke multiple tool calls in parallel using the "tool_calls" block to execute operations faster.
- Wait for the tool result to be returned by the system before taking another action.
- Every turn, you must output a tool call until you have fully completed the task and verified it.
- Once you have successfully edited the files and verified your changes, output the completion JSON block:
```json
{{
  "status": "complete",
  "summary": "Detailed description of what files you edited, why, and how you verified your changes."
}}
```
Example Completion:
```json
{{
  "status": "complete",
  "summary": "Successfully added delete button and dialog to unwinding screen widget."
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

        # Initialize and start DaemonManager
        dm = DaemonManager(directory_path)
        dm.start()

        try:
            system_prompt = self._build_execution_system_prompt(directory_path)
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Task instructions:\n{task['description']}\n\nPlease proceed to implement this task."}
            ]

            self.log(task["id"], f"Starting ReAct tool-use execution loop (Allowed Tools: {self.tools.get_available_tools()})...")
            
            max_turns = 30
            final_summary = ""
            
            for turn in range(max_turns):
                self.log(task["id"], f"Worker thinking... (Turn {turn + 1}/{max_turns})")
                
                # Apply context management and truncation before sending history to LLM
                pruned_messages = self._manage_and_truncate_context(messages)
                response_text = self.think_history(pruned_messages)
                
                # Try to extract a json block from the response
                json_block = None
                json_match = re.search(r"```json\s*(.*?)\s*```", response_text, re.DOTALL)
                if json_match:
                    try:
                        json_block = json.loads(json_match.group(1).strip(), strict=False)
                    except:
                        pass
                else:
                    try:
                        # Try parsing entire response
                        json_block = json.loads(response_text.strip(), strict=False)
                    except:
                        pass
                
                if json_block and isinstance(json_block, dict):
                    # Case 1: Completion
                    if json_block.get("status") == "complete":
                        final_summary = json_block.get("summary", response_text)
                        self.log(task["id"], f"Worker declared completion: {final_summary[:300]}")
                        break
                        
                    # Case 2: Parallel Tool Calls
                    if "tool_calls" in json_block and isinstance(json_block["tool_calls"], list):
                        tool_calls = json_block["tool_calls"]
                        self.log(task["id"], f"Agent decided to invoke {len(tool_calls)} tools in parallel...")
                        
                        results = []
                        with ThreadPoolExecutor(max_workers=min(len(tool_calls), 10)) as executor:
                            futures = []
                            for tc in tool_calls:
                                name = tc.get("tool")
                                args = tc.get("args", {})
                                futures.append((name, args, executor.submit(self.tools.execute_tool, name, args)))
                            
                            for name, args, fut in futures:
                                try:
                                    res = fut.result()
                                except Exception as e:
                                    res = f"Error executing tool: {str(e)}"
                                results.append(f"Tool: {name} (args: {json.dumps(args)})\nResult:\n{res}\n---")
                        
                        combined_result = "\n".join(results)
                        self.log(task["id"], f"Batch Tool Results received. Combined size: {len(combined_result)} characters.")
                        
                        # Feed back to message history
                        messages.append({"role": "assistant", "content": response_text})
                        messages.append({"role": "user", "content": combined_result})
                        continue
                        
                    # Case 3: Single Tool Call
                    tool_name = json_block.get("tool")
                    tool_args = json_block.get("args", {})
                    
                    # Check for alternative nested format: {"tool_name": {"arg1": "val1"}}
                    if not tool_name and len(json_block) == 1:
                        potential_tool = list(json_block.keys())[0]
                        if potential_tool in self.tools.get_available_tools():
                            tool_name = potential_tool
                            tool_args = json_block[potential_tool]
                            
                    if tool_name:
                        self.log(task["id"], f"Agent decided to invoke tool '{tool_name}' with args: {json.dumps(tool_args)}")
                        tool_result = self.tools.execute_tool(tool_name, tool_args)
                        self.log(task["id"], f"Tool Result: {tool_result[:500]}")
                        
                        # Feed back to message history
                        messages.append({"role": "assistant", "content": response_text})
                        messages.append({"role": "user", "content": f"Tool Result:\n{tool_result}"})
                        continue
                
                # Case 4: No structured block found or invalid JSON
                self.log(task["id"], f"Worker output was not a valid JSON block inside ```json. Output: {response_text[:300]}... Prompting to retry with correct format.")
                messages.append({"role": "assistant", "content": response_text})
                messages.append({"role": "user", "content": f"Error: Your previous response was invalid because it did not contain a single valid ```json block. Here is the raw output you returned:\n{response_text}\n\nYou MUST respond with ONLY a single ```json code block containing either a tool call (e.g. read_file, list_dir, grep_search, replace_file_content, run_command) or a completion status. No prose, no conversation, no apologies. Return ONLY the json block now."})
                continue
                
            else:
                self.log(task["id"], "Warning: Max execution turns reached. Terminating ReAct loop.")
                final_summary = "Max turns reached before completion."

            self._update_self_after_task(task, final_summary)
            return {"summary": final_summary, "task_id": task["id"]}
        finally:
            # Always stop DaemonManager to cleanly free resources
            dm.stop()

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
