from tools.read_file import read_file
from tools.write_file import write_file
from tools.replace_file_content import replace_file_content
from tools.run_command import run_command
from tools.list_dir import list_dir
from tools.grep_search import grep_search
from tools.web_search import web_search

class ToolRegistry:
    def __init__(self, allowed_tools: list):
        self.allowed_tools = allowed_tools or []
        self.tool_map = {
            "read_file": read_file,
            "write_file": write_file,
            "replace_file_content": replace_file_content,
            "run_command": run_command,
            "list_dir": list_dir,
            "grep_search": grep_search,
            "web_search": web_search
        }

    def get_available_tools(self) -> list:
        return [t for t in self.allowed_tools if t in self.tool_map]

    def execute_tool(self, name: str, args: dict) -> str:
        if name not in self.allowed_tools:
            return f"Error: Tool '{name}' is not allowed for this agent."
        func = self.tool_map.get(name)
        if not func:
            return f"Error: Tool '{name}' is not implemented."
        try:
            return func(**args)
        except Exception as e:
            return f"Error executing tool '{name}': {str(e)}"
