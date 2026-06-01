import os

def read_file(path: str) -> str:
    """Read the contents of a file."""
    try:
        if not os.path.exists(path):
            return f"Error: File does not exist at path '{path}'."
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"
